#!/usr/bin/env python3
"""Offline checks for the pass that joins closure proofs, the event registry and the sweep."""
from __future__ import annotations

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
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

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
        cls.other = new_project(cls.base / "work/other", **OTHER)
        cls.later = new_project(cls.base / "work/later", **LATER)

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
                self.assertEqual(self.rows(result), [("unresolved", [reason])])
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
        self.assertEqual(self.rows(result), [("unresolved", ["finish_response_missing"]), ("verified", [])])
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
                self.assertEqual(self.rows(result), [("verified", []), ("unresolved", [reason]), ("verified", [])])
                self.assertEqual({event["event_id"] for event in self.document()["events"]},
                                 {event_key(), event_key(task=OTHER_TASK)})

    def test_unreadable_evidence_is_inconclusive_and_named(self) -> None:
        self.project.response.chmod(0)
        self.policy["closures"].append(self.candidate_of_other())
        result = self.reconcile("incomplete", "closures_unresolved")
        self.assertEqual(self.rows(result), [("unresolved", ["evidence_unavailable"]), ("verified", [])])

    def test_marker_and_journal_without_a_response_are_visible_and_never_leased(self) -> None:
        self.policy["closures"] = [self.project.candidate(response=None)]
        for _ in range(2):
            result = self.reconcile("incomplete", "closures_unresolved")
            self.assertEqual(self.rows(result), [("unresolved", ["finish_response_missing"])])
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
        self.assertEqual(self.rows(result), [("unresolved", ["evidence_unavailable"])])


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
                self.assertEqual(self.rows(result), [("unresolved", [reason])])
        with self.subTest("receipt not saved yet"):
            shutil.rmtree(self.registry / "hints")
            self.save_hint(mode="managed")
            self.project.record(self.project.receipts()[:-2], stage="finalization")
            result = self.reconcile("incomplete", "closures_unresolved")
            self.assertEqual(self.rows(result), [("unresolved", ["receipt_missing"])])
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
        self.save_hint(mode="managed", checkout=str(self.root), spec_path=".ai/specs/change.md", task_path=None)
        published = self.record.read_bytes()
        self.record.write_bytes(self.unpublished)
        [row] = self.reconcile("incomplete", "closures_provisional")["closures"]
        self.assertEqual((row["task_id"], row["event"]["version"]), ("real-task", 1))
        self.record.write_bytes(published)
        [row] = self.reconcile()["closures"]
        self.assertEqual((row["event"]["version"], row["delivery"]["status"]), (2, "complete"))
        self.assertEqual(row["event"]["event_id"], event_key(task="real-task"))

    def test_cost_report_stays_available_and_its_records_do_not_change(self) -> None:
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
                         [("unresolved", ["receipt_missing"])])

    def test_unreadable_delivery_record_is_named_as_unavailable(self) -> None:
        self.policy["closures"] = []
        self.save_hint(mode="managed")
        self.project.write(self.record, b"{")
        self.assertEqual(self.rows(self.reconcile("incomplete", "closures_unresolved")),
                         [("unresolved", ["evidence_unavailable"])])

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
                         [("unresolved", ["response_invalid"])] * 2)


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

    def check_refused(self, candidate: Json, reason: str) -> None:
        for order in (1, -1):
            shutil.rmtree(self.registry)
            self.registry.mkdir(mode=0o700)
            self.policy["closures"] = [candidate, self.candidate_of_other()][::order]
            result = self.reconcile("incomplete", "closures_unresolved")
            self.assertEqual(self.rows(result), [("unresolved", [reason]), ("verified", [])][::order])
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
        self.check_refused(self.project.candidate(), "evidence_unavailable")

    def test_size_of_a_proof_and_of_the_registry_is_the_answer_of_its_candidate(self) -> None:
        self.policy["closures"] = [self.candidate_of_other()]
        self.reconcile()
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


if __name__ == "__main__":
    unittest.main()
