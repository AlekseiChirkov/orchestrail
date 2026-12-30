#!/usr/bin/env python3
"""Offline checks for the recovery command, its switch, the guard by hand and the whole path.

The command runs with the real journal, the real verification helper, the real delivery controller
and disposable repositories. Only the provider is played. A start of a check is counted in the
check itself, and a request where the provider receives it. Interruptions are exceptions at a saved
write, and one case ends the process for real.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
import contextlib
import copy
import fcntl
import functools
import hashlib
import importlib
import importlib.util
import io
import itertools
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
from types import ModuleType
from typing import Any
import unittest
from unittest import mock

# A compiled file beside the scripts would change them while they are measured.
sys.dont_write_bytecode = True
SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))


def load_script(name: str) -> ModuleType:
    """Load a script whose file name is no module name."""
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), SCRIPTS / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


JOURNAL = load_script("check-recovery-records")
PROVIDER = load_script("check-recovery-provider")
REPAIR = load_script("check-repair-episode")

import atomic_filesystem  # noqa: E402
import recovery_decision  # noqa: E402
import recovery_records  # noqa: E402
import recovery_resume  # noqa: E402
import recovery_runtime  # noqa: E402

COMMAND = SCRIPTS / "recovery.py"
recovery: Any = importlib.import_module(COMMAND.stem) if COMMAND.exists() else None

Json = dict[str, Any]

SWITCH = "ORCHESTRAIL_VERIFIED_RECOVERY"
ACTIONS = ("pin", "prepare", "settle", "check", "resume", "decide")
REFUSAL_FIELDS = {"schema_version", "kind", "action", "code", "message", "problems", "operations",
                  "quarantined"}
GUIDE = ROOT / "docs/VERIFIED-RECOVERY.md"
WORKFLOW = ROOT / "workflows/spec-run.md"
RULE = ROOT / "rules/contract-checkpoint-manual.md"
PROBE, RUN = recovery_runtime.probe_version, recovery_runtime._run
START = subprocess.run
STATE = """spec_path: {spec}

## Subtask Progress
T-01 | alpha | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: none
  target_files: src.py
  blocker: none
  notes:
"""
MARK = "do-not-repeat-this-value"

known, unknown, digest, write = JOURNAL.known, JOURNAL.unknown, JOURNAL.digest, JOURNAL.write


class Stopped(BaseException):
    """The process ends here. No handler of the tested code may survive it."""


def setUpModule() -> None:
    JOURNAL.setUpModule()


def tearDownModule() -> None:
    PROVIDER.tearDownModule()
    JOURNAL.tearDownModule()


def room() -> Path:
    return Path(JOURNAL._room.name)


def now(seconds: float = 0) -> str:
    moment = time.time() + seconds
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(moment)) + f".{int(moment % 1 * 1e6):06}Z"


def versioned(name: str, data: Json) -> Json:
    return {"schema_version": 1, "kind": name, **data}


def program(path: Path, version: str) -> None:
    write(path, f"#!/bin/sh\necho '{version}'\n")
    path.chmod(0o755)


@functools.cache
def installed(name: str) -> Path:
    """Return a private installation without the test suites."""
    home = room() / name
    for folder in ("scripts", "rules", "principles"):
        shutil.copytree(ROOT / folder, home / folder, symlinks=True,
                        ignore=shutil.ignore_patterns("check-*", "__pycache__", "audit-git-matrix"))
    return home


@functools.cache
def programs() -> Path:
    """Return the tool and the harness of all cases. The system looks at a new program for a while."""
    for name in ("tool", "harness"):
        program(room() / "programs" / name, f"{name} 1")
    return room() / "programs"


@functools.cache
def answer_of(path: str, data: bytes, limit: float) -> str:
    """Run a program for its version once for the same bytes. Every further answer is that one."""
    return RUN(path, limit)


@functools.cache
def status_answer(command: tuple[str, ...], files: str) -> Any:
    """Start a read-only status command once for the same arguments and task files."""
    return START(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=60)


def shared_status(command: Any, **settings: Any) -> Any:
    """Run a program, or repeat the answer of a status command about an unchanged task."""
    if not any(str(part).endswith(("controller-step.py", "repair-episode.py")) for part in command) \
            or "--task" not in command:
        return START(command, **settings)
    task = Path(command[command.index("--task") + 1])
    return status_answer(tuple(command), repr(os.environ.get("XDG_CONFIG_HOME")) + repr(sorted(
        (str(path), path.read_bytes()) for path in task.rglob("*") if path.is_file())))


@contextlib.contextmanager
def interrupted(point: tuple[int, str]) -> Iterator[None]:
    """End the process before or after one saved write of the journal."""
    install, count = atomic_filesystem.install_publication_file, itertools.count(1)

    def stopping(*arguments: Any) -> None:
        number = next(count)
        if point == (number, "before"):
            raise Stopped
        install(*arguments)
        if point == (number, "after"):
            raise Stopped

    with mock.patch.object(atomic_filesystem, "install_publication_file", stopping):
        yield


class Calls(unittest.TestCase):
    """Calls the command in this process, without a network, and reads its one object."""

    maxDiff = None
    pin_file: Path
    programs: Path
    work: Path
    task_directory: Path

    def switch(self, value: str | None) -> None:
        if value is None:
            os.environ.pop(SWITCH, None)
        else:
            os.environ[SWITCH] = value

    def open_command(self) -> None:
        if recovery is None:
            self.fail("scripts/recovery.py does not exist")
        self.programs = programs()
        self.enterContext(mock.patch.object(recovery_runtime, "_run", lambda path, limit: answer_of(
            path, Path(path).read_bytes(), limit)))
        self.enterContext(mock.patch.object(subprocess, "run", shared_status))
        self.enterContext(mock.patch.dict(os.environ))
        self.enterContext(mock.patch.object(
            socket, "socket", side_effect=AssertionError("a call opened a connection")))
        self.switch("on")

    def one_object(self, data: bytes) -> Json:
        self.assertEqual((data.count(b"\n"), data[-1:]), (1, b"\n"), data)
        document = json.loads(data)
        self.assertIsInstance(document, dict)
        return document

    def call(self, action: str, document: Any, *options: Any) -> tuple[int, Json]:
        data = document if isinstance(document, bytes) else json.dumps(document).encode()
        source, target = io.TextIOWrapper(io.BytesIO(data)), io.TextIOWrapper(io.BytesIO())
        with mock.patch.object(sys, "stdin", source), mock.patch.object(sys, "stdout", target):
            code = recovery.main([action, *map(str, options)])
        return code, self.one_object(target.buffer.getvalue())

    def spawn(self, script: Path, action: str, document: Any, *options: Any,
              **settings: Any) -> tuple[int, Json]:
        """Call the command as a program of its own."""
        done = subprocess.run([sys.executable, "-I", "-B", str(script), action, *map(str, options)],
                              input=json.dumps(document).encode(), capture_output=True, timeout=60,
                              **settings)
        self.assertEqual(done.stderr, b"")
        return done.returncode, self.one_object(done.stdout)

    def done(self, answer: tuple[int, Json]) -> Json:
        self.assertEqual(answer[0], 0, answer[1])
        return answer[1]

    def stopped(self, answer: tuple[int, Json], reason: str) -> Json:
        self.assertEqual(answer[0], 1, answer[1])
        decision = answer[1]["decision"]
        self.assertEqual((decision["decision"], decision["reason"]), ("stop", reason))
        self.assertFalse(decision["submission_allowed"])
        return answer[1]

    def refused(self, answer: tuple[int, Json], status: int, code: str | None = None) -> Json:
        self.assertEqual(answer[0], status, answer[1])
        document = answer[1]
        self.assertEqual(document.keys(), REFUSAL_FIELDS)
        self.assertEqual((document["schema_version"], document["kind"]), (1, "recovery_refusal"))
        if code is not None:
            self.assertEqual(document["code"], code)
        return document

    # Requests

    def pin_request(self, runtime: Path, *, scripts: Path = SCRIPTS, release: str = "release-1",
                    **others: Path) -> Json:
        helpers = {"check-helper": scripts / "scoped-verification.py",
                   "check-engine": scripts / "scoped_verification_engine.py",
                   "controller": scripts / "delivery_controller.py", **others}
        rows = [{"component_id": name.replace("_", "-"), "kind": "helper", "location": str(path)}
                for name, path in helpers.items()]
        rows += [{"component_id": name, "kind": name, "location": str(folder / name)}
                 for folder, name in ((runtime, "rules"), (runtime, "profile"),
                                      (self.programs, "tool"), (self.programs, "harness"))]
        return versioned("recovery_pin_request", {"release": release, "components": rows})

    @staticmethod
    def wire(kind: str, request: Json) -> Json:
        """Return a request of the journal as the command reads it."""
        return versioned(kind, {name: value for name, value in request.items()
                                if name not in ("pin", "loaded")})

    def places(self) -> tuple[Any, ...]:
        return "--pin", self.pin_file, "--work", self.work

    def resume_request(self, **changes: Any) -> Json:
        return versioned("recovery_resume_request", {
            "project_id": JOURNAL.PROJECT, "task_id": JOURNAL.TASK, "policy_generation": known(1),
            "purpose": "ordinary", "remaining_reservation": unknown(), "grants": [],
            "coverage": {"document": None, "reason": "not_supplied"}, **changes})

    def resume(self, *options: Any, task: Path | None = None, **changes: Any) -> Json:
        policy = options or ("--no-policy",)
        return self.done(self.call("resume", self.resume_request(**changes), *self.places(), "--task",
                                   task or self.task_directory, "--harness", "claude", *policy))

    def supplied_to_the_projection(self, **changes: Any) -> tuple[Json, Json]:
        """Return the documents that the command joined, and what it printed."""
        with mock.patch.object(recovery_resume, "project", wraps=recovery_resume.project) as joined:
            printed = self.resume(**changes)
        (documents,), _ = joined.call_args
        self.assertEqual(printed, recovery_resume.project(documents))
        return documents, printed

    @staticmethod
    def reasons(result: Json) -> list[str]:
        """Return the reasons of all holds but those of a task that has begun nothing yet."""
        return sorted(hold["reason"] for hold in result["holds"]
                      if hold["reason"] not in ("checkpoint_absent", "delivery_missing"))

    @staticmethod
    def rows(result: Json, kind: str) -> list[Json]:
        return [row for row in result["operations"] if row["type"] == kind]

    def assert_open(self, result: Json, record: Json, reason: str) -> Json:
        """Expect that a resume shows an open operation with its reference and obligations."""
        key = recovery_decision.operation_key(record["identity"])
        row, = (row for row in result["operations"] if row["operation_key"] == key)
        self.assertEqual((row["pending"], row["reason"]), (True, reason))
        self.assertIn("requests", row["sources"])
        self.assertIn({"operation_key": key, "role": record["identity"]["role"],
                       **record["artifact"]["value"]}, result["verified_references"])
        shown = {(row["obligation_id"], row["role"]) for row in result["obligations"]
                 if row["operation_key"] == key}
        self.assertEqual(shown, {(row["obligation_id"], row["role"])
                                 for row in record["obligations"]})
        self.assertFalse(result["authorizes_retry"])
        return row


class CommandCase(JOURNAL.JournalCase, Calls):
    """A repository in a directory with spaces, whose check counts its own starts."""

    is_pinned = True

    def setUp(self) -> None:
        self.open_command()
        super().setUp()

    def begin(self, hour: int = 10) -> None:
        self.root = room() / "case \u00fc with spaces"
        self.repo = self.work = self.root / "repo"
        self.task = self.task_directory = self.repo / JOURNAL.TASK_DIRECTORY
        self.common = self.repo / ".git"
        super().begin(hour)
        self.pin_file = self.root / "run.pin.json"
        write(self.task / "state.md", STATE.format(spec=".ai/specs/change.md"))
        if self.is_pinned:
            self.pin = self.done(self.call("pin", self.pin_request(self.root / "runtime"),
                                           "--pin", self.pin_file))

    def new_pin(self) -> Json:
        return {}  # The command makes the only pin.

    def publish(self) -> None:
        """Start again after one check has passed and a review has named its receipt."""
        saved = room() / "published case"
        if not saved.exists():
            self.publish_review(self.done(self.check()))
            shutil.copytree(self.root, saved, symlinks=True)
        shutil.rmtree(self.root)
        shutil.copytree(saved, self.root, symlinks=True)

    def common_fields(self, **changes: Any) -> Json:
        return super().common_fields(**{"repair_budget": unknown(), **changes})

    def check(self, *options: Any, **changes: Any) -> tuple[int, Json]:
        return self.call("check", self.wire("recovery_check_request", self.check_request(**changes)),
                         *self.places(), *options)

    def dispatch(self, attempt: str = "attempt-1", **changes: Any) -> tuple[int, Json]:
        return self.call("prepare", self.wire("recovery_worker_request",
                                              self.worker_request(attempt, **changes)),
                         *self.places())

    def settlement(self, revision: int = 1, state: str = "applied", attempt: str = "attempt-1",
                   **changes: Any) -> Json:
        evidence = None if state == "uncertain" else {**self.evidence(), "observed_at": now()}
        return versioned("recovery_settlement", {
            "identity": self.worker_identity(attempt), "expected_revision": revision,
            "state": state, "evidence": evidence, **changes})

    def settle_worker(self, *arguments: Any, **changes: Any) -> tuple[int, Json]:
        return self.call("settle", self.settlement(*arguments, **changes), "--work", self.repo)

    def grant(self, operation: str = "submit", target: str = "leaf-1", **changes: Any) -> Json:
        return {**self.research(target)["grant"], "operation": operation, "issued_at": now(-3600),
                "expires_at": now(3600), **changes}

    def journal(self) -> Any:
        """Return modes and bytes of the whole journal."""
        store = self.common / JOURNAL.STORE
        return JOURNAL.contents(store) if store.exists() else {}

    def document_for(self, action: str) -> tuple[Any, ...]:
        """Return a valid call of each action."""
        fields = {"schema_version": 1, "kind": "recovery_request"}
        operation = self.worker_request()["operation"]
        calls: dict[str, tuple[Any, ...]] = {
            "pin": (self.pin_request(self.root / "runtime"), "--pin", self.pin_file),
            "prepare": (self.wire("recovery_worker_request", self.worker_request()), *self.places()),
            "settle": (self.settlement(), "--work", self.repo),
            "check": (self.wire("recovery_check_request", self.check_request()), *self.places()),
            "resume": (self.resume_request(), *self.places(), "--task", self.task, "--harness",
                       "claude", "--no-policy"),
            "decide": ({**fields, "project_id": JOURNAL.PROJECT, "operation": operation,
                        "record": None, "used_grant_ids": [],
                        "snapshot": dict.fromkeys(recovery_decision.SNAPSHOT_FIELDS, unknown()),
                        "policy_generation": known(1), "runtime": None, "receipt": None,
                        "grants": {"submit": None, "read_back": None},
                        "counters": {"launches": 0, "input_changes": 0, "attempts": 0},
                        "purpose": "ordinary", "remaining_reservation": unknown(),
                        "new_risk": False, "now": now()},)}
        return calls[action]


# The switch and the outer form of a call

class SwitchTests(CommandCase):
    def test_only_the_value_on_uses_the_command(self) -> None:
        self.done(self.dispatch())
        before = JOURNAL.contents(self.root)
        for value in (None, "", "off", "ON", " on", "1", "true", "unknown"):
            self.switch(value)
            for action in ACTIONS:
                with self.subTest(value=value, action=action):
                    answer = self.refused(self.call(action, *self.document_for(action)), 3, "switched-off")
                    self.assertEqual(answer["action"], action)
        self.assertEqual(JOURNAL.contents(self.root), before)
        self.assertEqual(self.launches(), [])

        self.switch("on")
        self.stopped(self.dispatch(), "effect_unknown")

    def test_switch_that_is_turned_off_runs_safe_checks_again_and_keeps_what_is_open(self) -> None:
        self.publish()
        self.assertEqual(self.done(self.check())["action"], "reused")
        self.done(self.dispatch())
        before = self.journal()

        self.switch("off")
        self.refused(self.check(), 3, "switched-off")
        plain = subprocess.run(
            [sys.executable, "-I", "-B", str(SCRIPTS / "scoped-verification.py"), "run", "--task",
             str(self.task), "--work", str(self.repo), "--check", "test"],
            cwd=self.repo, capture_output=True, timeout=60)

        self.assertEqual(json.loads(plain.stdout)["action"], "executed")
        self.assertEqual(self.launches(), ["test", "test"])
        self.assertEqual(self.journal(), before)
        self.switch("on")
        row, = self.rows(self.resume(), "worker")
        self.assertTrue(row["pending"])


class InputTests(CommandCase):
    def test_input_that_is_no_single_object_is_refused_by_every_action(self) -> None:
        deep = b"[" * 200_000
        cases = {"nothing": b"", "text": b"text", "list": b"[]", "null": b"null", "two": b"{} {}",
                 "no UTF-8": b'{"a": "\xff"}', "infinite": b'{"schema_version": NaN}', "deep": deep,
                 "number": b"9" * 5000}
        before = self.journal()
        for action in ACTIONS:
            document, *options = self.document_for(action)
            repeated = b'{"schema_version": 1, ' + json.dumps(document).encode()[1:]
            for name, data in {**cases, "repeated key": repeated}.items():
                with self.subTest(action=action, input=name):
                    self.refused(self.call(action, data, *options), 2, "invalid-input")
        self.assertEqual(self.journal(), before)

    def test_changed_field_version_or_kind_is_refused_without_repeating_the_value(self) -> None:
        for action in ACTIONS:
            document, *options = self.document_for(action)
            changes: dict[str, Any] = {
                "version": {**document, "schema_version": 2},
                "version as truth": {**document, "schema_version": True},
                "kind": {**document, "kind": MARK}, "further field": {**document, "further": MARK}}
            for name in document:
                changes[f"without {name}"] = {key: value for key, value in document.items() if key != name}
                changes[f"other {name}"] = {**document, name: [{MARK: MARK}]}
            if action in ("prepare", "check"):
                changes["own pin"] = {**document, "pin": self.pin}
                changes["own statement"] = {**document, "loaded": {}}
            for name, changed in changes.items():
                with self.subTest(action=action, change=name):
                    answer = self.refused(self.call(action, changed, *options), 2, "invalid-input")
                    self.assertNotIn(MARK, json.dumps(answer))
        self.assertEqual((self.journal(), self.launches()), ({}, []))

    def test_text_that_is_no_unicode_still_gives_one_object(self) -> None:
        for name in ("project_id", "task_id"):
            code, answer = self.call("resume", self.resume_request(**{name: "\ud800"}),
                                     *self.document_for("resume")[1:])
            self.assertIn((code, answer["kind"]), ((0, "recovery_resume"), (2, "recovery_refusal")))

    def test_unknown_action_and_wrong_option_are_refused(self) -> None:
        document, *options = self.document_for("prepare")
        for values in ([], [MARK], ["--pin"], ["prepare"], ["prepare", *options[:2]],
                       ["prepare", *options, MARK], ["prepare", *options, "--limit", "1"],
                       ["prepare", "--pin", "run.pin.json", "--work", self.repo],
                       ["prepare", "--pin", self.pin_file, "--work", "."],
                       ["check", *options, "--limit", MARK], ["check", *options, "--limit", "-1"],
                       ["check", *options, "--limit", "nan"],
                       ["resume", *options, "--task", self.task, "--harness", MARK]):
            with self.subTest(values=len(values)):
                with mock.patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(
                        json.dumps(document).encode()))), mock.patch.object(
                        sys, "stdout", io.TextIOWrapper(io.BytesIO())) as target:
                    code = recovery.main([str(value) for value in values])
                    data = target.buffer.getvalue()
                self.assertNotIn(MARK.encode(), data)
                self.refused((code, self.one_object(data)), 2)
        self.assertEqual(self.journal(), {})

    def test_path_outside_of_the_work_tree_is_refused(self) -> None:
        for name, blocker in (("task", "path-invalid"), ("ai_dir", "check-undefined")):
            code, result = self.check(**{name: "../outside"})
            self.assertEqual((code, result["action"], result["blocker"], result["evidence"]),
                             (1, "not-started", blocker, None))
        self.refused(self.call("resume", self.resume_request(), *self.places(), "--task", self.root,
                               "--harness", "claude", "--no-policy"), 2, "invalid-input")
        self.refused(self.call("prepare", self.document_for("prepare")[0], "--pin", self.pin_file,
                               "--work", self.root), 2, "not-a-repository")
        self.assertEqual(self.launches(), [])

    def test_decide_prints_the_decision_and_its_exit_code(self) -> None:
        request = self.document_for("decide")[0]
        measured = recovery_runtime.measure(
            self.pin, PROBE, {row["component_id"]: known(row["location"])
                              for row in self.pin["components"] if row["kind"] == "helper"})
        for runtime, code in ((None, 1), (measured, 0)):
            with self.subTest(code=code):
                asked = {**request, "runtime": runtime}
                self.assertEqual(self.call("decide", asked), (code, recovery_decision.decide(asked)))


# The pin

class PinTests(CommandCase):
    is_pinned = False

    def own_programs(self) -> None:
        self.programs = self.root / "programs"
        shutil.copytree(programs(), self.programs)

    def make(self, request: Json | None = None) -> tuple[int, Json]:
        return self.call("pin", request or self.pin_request(self.root / "runtime"), "--pin", self.pin_file)

    def test_repeat_returns_the_first_pin_also_after_a_change(self) -> None:
        self.own_programs()
        first = self.done(self.make())
        data = self.pin_file.read_bytes()
        self.assertEqual((json.loads(data), first["kind"], self.pin_file.stat().st_mode & 0o777),
                         (first, "runtime_pin", 0o600))
        write(self.root / "runtime/profile", "profile 2\n")
        program(self.programs / "harness", "harness 2")

        request = self.pin_request(self.root / "runtime")
        for rows in (request["components"], request["components"][::-1]):
            self.assertEqual(self.done(self.make({**request, "components": rows})), first)
        self.assertEqual(self.pin_file.read_bytes(), data)

    def test_no_other_pin_replaces_the_saved_one(self) -> None:
        self.done(self.make())
        data, runtime = self.pin_file.read_bytes(), self.root / "runtime"
        self.refused(self.make(self.pin_request(runtime, release="release-2")), 2, "pin-exists")
        self.refused(self.make(self.pin_request(runtime, other=SCRIPTS / "recovery_decision.py")),
                     2, "pin-exists")
        self.assertEqual(self.pin_file.read_bytes(), data)

    def test_pin_without_the_used_helper_or_a_measurable_runtime_is_not_saved(self) -> None:
        self.own_programs()
        request = self.pin_request(self.root / "runtime")
        rows = [row for row in request["components"] if row["component_id"] != "check-helper"]
        self.refused(self.make({**request, "components": rows}), 2, "helper-not-pinned")
        write(self.programs / "tool", "#!/bin/sh\nexit 1\n")
        self.refused(self.make(), 2, "invalid-input")
        self.assertFalse(self.pin_file.exists())

    def test_nothing_starts_without_a_usable_pin(self) -> None:
        for answer in (self.check(), self.dispatch()):
            self.assertIn("the owner of the run creates it with the action pin",
                          self.stopped(answer, "runtime_unknown")["message"])
        self.assertIn("runtime_unknown", self.reasons(self.resume()))
        self.assertFalse(self.pin_file.exists())
        target = write(self.root / "elsewhere.json", json.dumps({"kind": "runtime_pin"}))
        valid = self.root / "valid.json"
        self.done(self.call("pin", self.pin_request(self.root / "runtime"), "--pin", valid))
        for name, make in {"damaged": lambda: write(self.pin_file, "{"),
                           "another form": lambda: shutil.copy(target, self.pin_file),
                           "directory": self.pin_file.mkdir,
                           "link": lambda: self.pin_file.symlink_to(target),
                           "link to a valid pin": lambda: self.pin_file.symlink_to(valid)}.items():
            with self.subTest(pin=name):
                make()
                self.refused(self.check(), 2, "invalid-input")
                self.refused(self.dispatch(), 2, "invalid-input")
                self.assertIn("runtime_missing", self.reasons(self.resume()))
                shutil.rmtree(self.pin_file) if self.pin_file.is_dir() and not \
                    self.pin_file.is_symlink() else self.pin_file.unlink()
        self.assertEqual((self.launches(), self.operations()), ([], []))

    def test_pin_that_another_call_saved_first_is_kept(self) -> None:
        other, run = b'{"saved": "by another call"}', recovery_runtime._run

        def measured_beside_another_call(path: str, limit: float) -> str:
            self.pin_file.write_bytes(other)
            return run(path, limit)

        with mock.patch.object(recovery_runtime, "_run", measured_beside_another_call):
            self.refused(self.make(), 3, "busy")
        self.assertEqual(self.pin_file.read_bytes(), other)

    def test_pin_of_another_helper_is_a_mistake_in_the_call(self) -> None:
        rows = [row for row in self.pin_request(self.root / "runtime")["components"]
                if row["component_id"] != "check-helper"]
        write(self.pin_file, json.dumps(recovery_runtime.create_pin(
            rows, release="release-1", now=now(), probe=PROBE)))
        self.refused(self.check(), 2, "helper-not-pinned")
        self.assertEqual(self.launches(), [])

    def test_pin_that_cannot_be_saved_is_reported(self) -> None:
        self.pin_file = self.root / "absent/run.pin.json"
        self.refused(self.make(), 3, "not-saved")


# Checks

class CheckTests(CommandCase):
    def test_unchanged_published_check_is_reused_without_a_start(self) -> None:
        first = self.done(self.check())
        self.assertEqual((first["action"], self.launches()), ("executed", ["test"]))
        self.publish_review(first)

        for review in (JOURNAL.REVIEW, "reviews/2"):
            with self.subTest(review=review):
                result = self.done(self.check(review=known(review)))

                self.assertEqual((result["decision"]["decision"], result["action"], result["evidence"]),
                                 ("reuse", "reused", "current"))
                self.assertEqual(result["receipt"], first["receipt"])
                self.assertEqual(result["independent_review"], "required")
                self.assertNotIn("verdict", result)
        self.assertEqual(self.launches(), ["test"])

    def test_saved_result_is_returned_only_while_inputs_and_policy_hold(self) -> None:
        changes: dict[str, tuple[Callable[[], object], Json]] = {
            "ignored input": (lambda: write(self.repo / "ignored/dependency.txt", "dependency 2\n"), {}),
            "policy": (lambda: write(self.root / "policy.md", "policy 2\n"), {}),
            "policy generation": (lambda: None, {"policy_generation": known(2)})}
        for name, (change, fields) in changes.items():
            with self.subTest(changed=name):
                self.begin()
                self.publish()
                change()
                self.assertEqual(self.done(self.check(**fields))["action"], "executed")
                self.assertEqual(self.launches(), ["test", "test"])

    def test_result_that_does_not_count_and_the_launch_limit_give_exit_one(self) -> None:
        self.act("echo 'VALUE = 2' > src.py")
        code, stale = self.check()
        self.assertEqual((code, stale["action"], stale["evidence"], stale["blocker"]),
                         (1, "executed", "stale", None))
        self.act("")
        self.done(self.check())

        self.assertEqual(self.stopped(self.check(), "launch_limit")["blocker"], "launch_limit")
        self.assertEqual(self.launches(), ["test", "test"])

    def test_result_with_a_blocker_never_gives_exit_zero(self) -> None:
        """The journal gives no current evidence beside a blocker now, and the command relies on neither."""
        result = {**self.done(self.check()), "blocker": "launch_limit"}
        with mock.patch.object(recovery_records, "run_check", return_value=result):
            self.assertEqual(self.check(), (1, result))

    def test_check_above_the_time_limit_stays_open(self) -> None:
        self.act("sleep 30")
        code, result = self.check("--limit", "2")

        self.assertEqual((code, result["action"], result["evidence"]), (1, "unknown", None))
        self.assertIsNotNone(result["open_operation"])
        self.assert_no_child()
        self.act("")
        self.stopped(self.check(), "launch_uncertain")
        self.assertEqual(self.launches(), ["test"])


class SecondLookTests(JOURNAL.PublishedCase):
    """A pin of the present behavior: the second look before a reuse survives a broken probe."""

    def test_probe_without_a_valid_answer_at_the_second_look_starts_nothing(self) -> None:
        asked: list[str] = []

        def probe(component: Json) -> Any:
            asked.append(component["component_id"])
            return self.probe(component) if len(asked) <= 2 else {"value": 1, "reason": None}

        result = self.run_check(probe=probe)

        self.assertGreater(len(asked), 2, "there was no second look")
        self.assertEqual((result["action"], result["blocker"], result["evidence"]),
                         ("not-started", "receipt-exchanged", None))
        self.assertIsNone(result["open_operation"])
        self.assertEqual(self.launches(), ["test"])
        self.assertEqual(self.run_check()["action"], "reused")


# Workers

class WorkerTests(CommandCase):
    def test_worker_starts_once_and_is_settled_by_evidence(self) -> None:
        first = self.done(self.dispatch())
        self.assertTrue(first["decision"]["submission_allowed"])
        self.stopped(self.dispatch(), "effect_unknown")
        self.stopped(self.dispatch("attempt-2"), "effect_unknown")

        request = self.settlement()
        saved = self.done(self.call("settle", request, "--work", self.repo))
        self.assertEqual((saved["kind"], saved["state"], saved["revision"]),
                         ("recovery_operation", "applied", 2))
        self.assertEqual(self.done(self.call("settle", request, "--work", self.repo)), saved)
        again = self.done(self.dispatch())
        self.assertEqual((again["decision"]["decision"], again["decision"]["reason"],
                          again["decision"]["submission_allowed"]), ("reuse", "effect_applied", False))

    def test_replacement_needs_the_proof_that_the_first_worker_did_nothing(self) -> None:
        self.done(self.dispatch())
        self.done(self.settle_worker(1, "verified-unapplied"))

        second = self.done(self.dispatch("attempt-2"))

        self.assertTrue(second["decision"]["submission_allowed"])
        self.assertEqual(second["record"]["lineage"],
                         recovery_decision.operation_key(self.worker_identity("attempt-1")))

    def test_settlement_of_another_revision_or_operation_is_refused(self) -> None:
        self.refused(self.settle_worker(), 2, "operation-missing")
        self.done(self.dispatch())
        self.refused(self.settle_worker(2), 2, "revision-conflict")
        self.refused(self.settle_worker(attempt="attempt-9"), 2, "operation-missing")
        self.refused(self.call("settle", self.settlement(evidence=None), "--work", self.repo), 2)
        self.stopped(self.dispatch(), "effect_unknown")

    def test_check_operation_is_not_settled_by_hand(self) -> None:
        with interrupted((1, "after")), self.assertRaises(Stopped):
            self.check()
        record, = self.operations()
        operation = record["operation"]
        evidence = {**self.evidence(), "observed_at": now(), **{
            name: operation[name] for name in ("target", "payload_digest", "external_reference")}}
        for state in ("applied", "verified-unapplied"):
            self.refused(self.call("settle", self.settlement(
                state=state, identity=record["identity"], evidence=evidence), "--work", self.repo),
                2, "invalid-input")
        self.assertEqual(self.operations(), [record])

    def test_command_prepares_no_provider_operation(self) -> None:
        request = self.document_for("prepare")[0]
        for kind in ("provider", "check"):
            changed = {**request, "operation": {**request["operation"], "type": kind,
                                                "external_reference": known("merge:1")}}
            self.refused(self.call("prepare", changed, *self.places()), 2, "invalid-input")
        self.assertEqual(self.operations(), [])


# Interruptions

class InterruptionTests(CommandCase):
    """After an interruption at each saved write the resume, the command and the decision agree."""

    def judged(self, record: Json) -> tuple[Json, Json]:
        """Return the resume, and the decision about the request that it has built."""
        documents, printed = self.supplied_to_the_projection()
        request, = (row for row in documents["requests"] if row["record"] == record)
        _, decision = self.call("decide", request)
        key = recovery_decision.operation_key(record["identity"])
        row, = (row for row in printed["operations"] if row["operation_key"] == key)
        self.assertEqual((row["reason"], row["next_action"]),
                         (decision["reason"], decision["next_action"]))
        return printed, decision

    def test_worker_that_was_interrupted_at_each_write_is_shown_and_never_started_twice(self) -> None:
        steps: dict[tuple[str, tuple[int, str]], str | None] = {
            ("prepare", (1, "before")): None, ("prepare", (1, "after")): "prepared",
            ("settle", (1, "before")): "prepared", ("settle", (1, "after")): "applied"}
        for (step, point), state in steps.items():
            with self.subTest(step=step, point=point):
                self.begin()
                if step == "settle":
                    self.done(self.dispatch())
                with interrupted(point), self.assertRaises(Stopped):
                    self.dispatch() if step == "prepare" else self.settle_worker()

                records = self.operations()
                self.assertEqual([record["state"] for record in records], [state] if state else [])
                if state is None:
                    self.assertEqual(self.resume()["operations"], [])
                    self.assertTrue(self.done(self.dispatch())["decision"]["submission_allowed"])
                elif state == "prepared":
                    printed, judged = self.judged(records[0])
                    row = self.assert_open(printed, records[0], "effect_unknown")
                    self.assertEqual(row["next_action"], "read_back")
                    self.assertEqual(judged, self.stopped(self.dispatch(), "effect_unknown")["decision"])
                else:
                    self.assertEqual(self.done(self.dispatch())["decision"]["reason"], "effect_applied")

    def test_check_that_was_interrupted_at_each_write_is_shown_and_counted(self) -> None:
        steps: dict[tuple[int, str], tuple[str | None, int]] = {
            (1, "before"): (None, 0), (1, "after"): ("prepared", 0),
            (2, "before"): ("prepared", 1), (2, "after"): ("applied", 1)}
        for point, (state, started) in steps.items():
            with self.subTest(point=point):
                self.begin()
                with interrupted(point), self.assertRaises(Stopped):
                    self.check()

                records = self.operations()
                self.assertEqual(([record["state"] for record in records], len(self.launches())),
                                 ([state] if state else [], started))
                if state == "prepared":
                    printed, judged = self.judged(records[0])
                    row = self.assert_open(printed, records[0], "launch_uncertain")
                    self.assertEqual(row["next_action"], "record_blocker")
                    if not started:  # Without an answer the check itself says the same.
                        stopped = self.stopped(self.check(), "launch_uncertain")["decision"]
                        self.assertEqual({**judged, "reference": None}, {**stopped, "reference": None})
                        self.assertEqual(self.launches(), [])
                        continue
                self.done(self.check())
                self.assertEqual(len(self.launches()), started + 1)

    def test_killed_command_leaves_its_check_open(self) -> None:
        self.act('kill -9 "$PPID" "$(cat ../victim)"')
        self.assertEqual(self.exit_code(self.separate(self.check)), -signal.SIGKILL)
        self.act("")

        record, = self.operations()
        self.assert_open(self.resume(), record, "launch_uncertain")
        self.stopped(self.check(), "launch_uncertain")
        self.assertEqual(self.launches(), ["test"])


# The documents of a resume

class ResumeTests(CommandCase):
    def test_result_is_the_projection_and_nothing_is_written(self) -> None:
        self.publish()
        self.done(self.dispatch())
        before = JOURNAL.contents(self.root)

        documents, printed = self.supplied_to_the_projection()

        self.assertEqual(JOURNAL.contents(self.root), before)
        self.assertEqual((printed["schema_version"], printed["kind"], self.reasons(printed)),
                         (1, "recovery_resume", []))
        self.assertEqual(documents["delivery"]["document"], None)
        self.assertEqual([row["leaf_id"] for row in documents["repair"]], ["T-01"])
        self.assertEqual(documents["journal"]["document"], self.operations())
        self.assertEqual(printed["runtime"]["state"], "unchanged")

    def test_operations_of_another_task_are_not_supplied(self) -> None:
        other = self.worker_request()
        other["identity"]["task_id"] = "task-2"
        self.done(self.call("prepare", self.wire("recovery_worker_request", other), *self.places()))
        documents, printed = self.supplied_to_the_projection()
        self.assertEqual((documents["journal"]["document"], documents["requests"], self.reasons(printed)),
                         ([], [], []))

    def test_every_open_or_unapplied_operation_has_its_request(self) -> None:
        self.done(self.dispatch())
        self.done(self.settle_worker(1, "verified-unapplied"))
        self.done(self.dispatch("attempt-2"))
        with interrupted((1, "after")), self.assertRaises(Stopped):
            self.check()

        documents, printed = self.supplied_to_the_projection()

        self.assertEqual(self.reasons(printed), [])
        self.assertEqual(len(documents["requests"]), 3)
        for row in printed["operations"]:
            self.assertIn("requests", row["sources"])

    def test_grants_of_the_caller_only_change_what_is_shown(self) -> None:
        self.done(self.dispatch())
        self.done(self.settle_worker(1, "verified-unapplied"))
        grants = [self.grant(), self.grant("read-back")]

        for order in (grants, grants[::-1]):
            row, = self.resume(grants=order)["operations"]
            self.assertEqual((row["reason"], row["next_action"]), ("retry_authorized", "submit"))
        for refused in ([grants[0], self.grant(grant_id="grant-2")], [None], {}, [{}]):
            self.refused(self.call("resume", self.resume_request(grants=refused), *self.places(),
                                   "--task", self.task, "--harness", "claude", "--no-policy"),
                         2, "invalid-input")

    def test_grant_that_another_operation_used_permits_nothing(self) -> None:
        used = self.grant()
        for attempt, grant in (("attempt-1", used), ("attempt-2", self.grant(grant_id="grant-2"))):
            self.done(self.dispatch(attempt, grant=grant))
            self.done(self.settle_worker(1, "verified-unapplied", attempt))

        result = self.resume(grants=[used], purpose="research", remaining_reservation=known("1"))

        self.assertEqual(self.reasons(result), [])
        row, = (row for row in result["operations"] if row["operation_key"]
                == recovery_decision.operation_key(self.worker_identity("attempt-2")))
        self.assertEqual(row["reason"], "grant_used")

    def test_no_part_of_the_result_is_accepted_as_a_grant(self) -> None:
        self.done(self.dispatch())
        result = self.resume(grants=[self.grant("read-back")])
        self.assertIs(result["authorizes_retry"], False)
        for name in ("submission_allowed", "read_back_allowed", "grant_id"):
            self.assertNotIn(f'"{name}"', json.dumps(result))
        parts = [result, *result["next_actions"], *result["operations"], *result["obligations"]]
        self.assertGreater(len(parts), 3)
        before = self.journal()
        for index, part in enumerate(parts):
            with self.subTest(part=index):
                self.refused(self.dispatch("attempt-2", grant=part), 2, "invalid-input")
                self.refused(self.check(grant=part), 2, "invalid-input")
                self.refused(self.call("resume", self.resume_request(grants=[part]), *self.places(),
                                       "--task", self.task, "--harness", "claude"), 2, "invalid-input")
        self.assertEqual(self.journal(), before)

    def test_coverage_is_no_hold_only_when_it_was_not_requested(self) -> None:
        for coverage, expected in (({"document": None, "reason": "not_supplied"}, []),
                                   ({"document": None, "reason": "coverage_unavailable"},
                                    ["coverage_unavailable"]),
                                   ({"document": None, "reason": "coverage_invalid"}, ["coverage_invalid"]),
                                   ({"document": {"kind": "coverage"}, "reason": None},
                                    ["coverage_refused"])):
            self.assertEqual(self.reasons(self.resume(coverage=coverage)), expected)
        for coverage in ({"document": None, "reason": "forgotten"}, {"document": None, "reason": None},
                         {"document": {}, "reason": "not_supplied"}, None):
            self.refused(self.call("resume", self.resume_request(coverage=coverage), *self.places(),
                                   "--task", self.task, "--harness", "claude"), 2, "invalid-input")

    def test_unusable_journal_is_a_hold_and_stops_new_work(self) -> None:
        self.done(self.dispatch())
        write(self.store() / "foreign.txt", "foreign")

        self.assertIn("journal_missing", self.reasons(self.resume()))
        answer = self.refused(self.dispatch("attempt-2"), 3, "store-damaged")
        self.assertEqual((len(answer["problems"]), len(answer["operations"])), (1, 1))

    def test_delivery_that_cannot_be_read_is_never_a_missing_one(self) -> None:
        self.done(self.dispatch())
        folder = self.common / "orchestrail-delivery"
        for name, make in {
                "damaged": lambda: write(folder / ("0" * 64 + ".json"), "{"),
                "without a specification": lambda: write(self.task / "state.md", STATE.replace(
                    "spec_path: {spec}\n", ""))}.items():
            with self.subTest(delivery=name):
                make()
                hold, = (hold for hold in self.resume()["holds"] if hold["source"] == "delivery")
                self.assertEqual((hold["reason"], hold["role"]), ("delivery_refused", None))


class CollectionTests(CommandCase):
    """What cannot be read, or is written in another way, is never shown as something that never was."""

    def holds(self, *options: Any) -> list[tuple[str, str | None]]:
        return [(hold["reason"], hold["leaf_id"]) for hold in self.resume(*options)["holds"]]

    def test_place_that_cannot_be_read_is_never_an_absent_one(self) -> None:
        def file_in_place(path: Path) -> None:
            write(path, "a file")

        def closed(path: Path) -> None:
            path.mkdir(parents=True)
            path.chmod(0)

        def link_to_nothing(path: Path) -> None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.symlink_to(self.root / "nothing")

        places = {"checkpoints": (self.task, "checkpoint_refused"),
                  "checkpoints/attempts": (self.task, "checkpoint_refused"),
                  "repairs": (self.task, "repair_refused"),
                  "orchestrail-delivery": (self.common, "delivery_refused"),
                  JOURNAL.STORE: (self.common, "journal_missing")}
        makers = [file_in_place, link_to_nothing] + ([] if os.geteuid() == 0 else [closed])
        for (name, (folder, reason)), make in itertools.product(places.items(), makers):
            with self.subTest(place=name, made=make.__name__):
                self.begin()
                make(folder / name)
                try:
                    holds = [hold for hold in self.resume()["holds"] if hold["reason"] == reason]
                finally:
                    if (folder / name).exists():
                        (folder / name).chmod(0o700)
                self.assertTrue(holds)
                self.assertIsNone(holds[0]["role"])

    @unittest.skipIf(os.geteuid() == 0, "permissions do not bind this user")
    def test_closed_directory_deep_in_the_task_is_never_an_empty_one(self) -> None:
        for name in ("repairs/bookkeeping/T-01", "verification/reviews/T-01", "T-01-alpha"):
            with self.subTest(directory=name):
                directory = self.task / name
                directory.mkdir(parents=True)
                directory.chmod(0)
                try:
                    reasons = self.reasons(self.resume())
                finally:
                    directory.chmod(0o700)
                    directory.rmdir()
                self.assertLessEqual({"checkpoint_refused", "repair_refused"}, set(reasons))

    def test_unreadable_state_is_no_task_without_leaves(self) -> None:
        for data in (b"\xff", b""):
            (self.task / "state.md").write_bytes(data)
            self.assertIn(("repair_missing", None), self.holds())

    def test_leaf_is_found_in_every_form_and_in_the_checkpoints(self) -> None:
        state = STATE.format(spec=".ai/specs/change.md")
        for head in ("- T-01 | alpha", "* T-01 | alpha", "  T-01 | alpha", "T-01| alpha", "`T-01` | alpha",
                     "- [composite] T-01 | alpha"):
            with self.subTest(head=head):
                write(self.task / "state.md", state.replace("T-01 | alpha", head))
                documents, _ = self.supplied_to_the_projection()
                self.assertEqual([row["leaf_id"] for row in documents["repair"]], ["T-01"])
        write(self.task / "state.md", state)
        write(self.task / "checkpoints/attempts/T-02.implementer.1.json", "damaged")
        documents, _ = self.supplied_to_the_projection()
        self.assertEqual([row["leaf_id"] for row in documents["repair"]], ["T-01", "T-02"])

    def test_repair_policy_of_the_user_counts_unless_it_is_excluded(self) -> None:
        write(self.root / "config/orchestrail/repair-policy.json", "damaged")
        os.environ["XDG_CONFIG_HOME"] = str(self.root / "config")
        self.assertNotIn(("repair_refused", "T-01"), self.holds("--no-policy"))
        answer = self.done(self.call("resume", self.resume_request(), *self.places(), "--task",
                                     self.task, "--harness", "claude"))
        self.assertIn("repair_refused", self.reasons(answer))

    def test_attempt_that_was_lost_is_counted(self) -> None:
        for number in (1, 2):
            name = f"T-01.implementer.{number}"
            self.done(self.dispatch(name))
            self.done(self.settle_worker(1, "verified-unapplied", name))
        first, _ = self.operations()
        shutil.rmtree(self.folder(first))

        documents, printed = self.supplied_to_the_projection()

        self.assertEqual([row["counters"]["attempts"] for row in documents["requests"]], [2])
        self.assertEqual(self.reasons(printed), ["attempt_missing"])


# Parts that are not available

class UnavailableTests(CommandCase):
    def test_missing_part_gives_no_decision_and_keeps_the_open_operation(self) -> None:
        self.done(self.dispatch())
        before = self.journal()
        scripts = installed("incomplete") / "scripts"
        needed = {"recovery_decision.py": "decide", "recovery_runtime.py": "check",
                  "recovery_records.py": "prepare", "recovery_resume.py": "resume",
                  "delivery_controller.py": "check"}
        for name, action in needed.items():
            with self.subTest(missing=name, action=action):
                (scripts / name).rename(scripts / f"{name}.away")
                try:
                    answer = self.spawn(scripts / "recovery.py", action, *self.document_for(action))
                finally:
                    (scripts / f"{name}.away").rename(scripts / name)
                document = self.refused(answer, 3, "part-unavailable")
                self.assertNotIn("decision", document)
        self.assertEqual((self.journal(), self.launches()), (before, []))

    def test_missing_status_command_is_a_hold(self) -> None:
        scripts = installed("incomplete") / "scripts"
        for name, reason in (("controller-step.py", "checkpoint_missing"),
                             ("repair-episode.py", "repair_missing")):
            with self.subTest(missing=name):
                (scripts / name).rename(scripts / f"{name}.away")
                try:
                    answer = self.spawn(scripts / "recovery.py", "resume", *self.document_for("resume"))
                finally:
                    (scripts / f"{name}.away").rename(scripts / name)
                self.assertIn(reason, self.reasons(self.done(answer)))

    def test_unusable_journal_or_mode_gives_no_decision(self) -> None:
        write(self.root / "home/scripts/capture-output.sh", "exit 1\n")
        with mock.patch.dict(os.environ, ORCHESTRAIL_OUTPUT_CAPTURE="on",
                             ORCHESTRAIL_HOME=str(self.root / "home")):
            self.refused(self.check(), 3, "capture-mode")
        self.done(self.dispatch())
        with (self.store() / "lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.refused(self.dispatch("attempt-2"), 3, "busy")
        folder = self.common / JOURNAL.STORE
        for mode in (0o777,) if os.geteuid() == 0 else (0o500, 0o777):
            with self.subTest(mode=oct(mode)):
                folder.chmod(mode)
                self.addCleanup(folder.chmod, 0o700)
                other = self.worker_request()
                other["identity"]["task_id"] = f"task-{mode}"
                self.refused(self.call("prepare", self.wire("recovery_worker_request", other),
                                       *self.places()), 3)
        folder.chmod(0o700)
        self.assertEqual((len(self.operations()), self.launches()), (1, []))

    def test_closed_output_gives_exit_three_and_the_intent_stays(self) -> None:
        document, *options = self.document_for("prepare")
        command = [sys.executable, "-I", "-B", str(COMMAND), "prepare", *map(str, options)]
        reader, writer = os.pipe()
        os.close(reader)
        try:
            broken = subprocess.run(command, input=json.dumps(document).encode(), stdout=writer,
                                    stderr=subprocess.PIPE, timeout=60)
        finally:
            os.close(writer)
        closed = subprocess.run(["sh", "-c", 'exec "$@" >&-', "sh", *command],
                                input=json.dumps(document).encode(), stderr=subprocess.PIPE, timeout=60)

        self.assertEqual([(done.returncode, done.stderr) for done in (broken, closed)], [(3, b"")] * 2)
        self.stopped(self.dispatch(), "effect_unknown")

    def test_ignored_end_of_children_in_the_caller_does_not_matter(self) -> None:
        document, *options = self.document_for("check")
        result = self.done(self.spawn(
            COMMAND, "check", document, *options,
            preexec_fn=lambda: signal.signal(signal.SIGCHLD, signal.SIG_IGN)))
        self.assertEqual((result["action"], self.launches()), ("executed", ["test"]))

    def test_older_interpreter_is_reported_as_unavailable(self) -> None:
        start = (f"import runpy, sys; sys.version_info = (3, 10, 0, 'final', 0); "
                 f"runpy.run_path({str(COMMAND)!r}, run_name='__main__')")
        done = subprocess.run([sys.executable, "-I", "-B", "-c", start], input=b"{}",
                              capture_output=True, timeout=60)
        self.refused((done.returncode, self.one_object(done.stdout)), 3, "interpreter-unavailable")


class UpgradeTests(CommandCase):
    """Two installations. The second one is used after an upgrade that left the pin as it was."""

    is_pinned = False

    def test_new_worker_from_a_moved_installation_gets_no_reuse_and_no_start(self) -> None:
        old, new = (installed(name) / "scripts" for name in ("first", "second"))
        request = self.pin_request(self.root / "runtime", scripts=old, directory=old)
        pin = self.done(self.spawn(old / "recovery.py", "pin", request, "--pin", self.pin_file))
        check, *places = self.document_for("check")
        worker = self.document_for("prepare")[0]
        self.publish_review(self.done(self.spawn(old / "recovery.py", "check", check, *places)))
        self.assertEqual(self.done(self.spawn(old / "recovery.py", "check", check, *places))["action"],
                         "reused")
        self.done(self.spawn(old / "recovery.py", "prepare", worker, *places))
        data = self.pin_file.read_bytes()

        command = new / "recovery.py"
        self.stopped(self.spawn(command, "check", check, *places), "runtime_changed")
        other = copy.deepcopy(worker)
        other["identity"]["operation_id"] = "dispatch-2"
        self.stopped(self.spawn(command, "prepare", other, *places), "runtime_changed")
        self.assertEqual(self.done(self.spawn(command, "pin", request, "--pin", self.pin_file)), pin)
        result = self.done(self.spawn(command, "resume", *self.document_for("resume")))

        self.assertIn("runtime_changed", self.reasons(result))
        self.assertIn("loaded_elsewhere", [row["reason"] for row in result["runtime"]["differences"]])
        row, = self.rows(result, "worker")
        self.assertEqual((row["pending"], row["next_action"]), (True, "read_back"))
        self.assertEqual((self.launches(), self.pin_file.read_bytes()), (["test"], data))
        settled = self.done(self.spawn(command, "settle", self.settlement(), "--work", self.repo))
        self.assertEqual(settled["state"], "applied")


# The delivery

class WallClock:
    """The present time, or an earlier one that a test lets pass."""

    def __init__(self, offset: float = 0) -> None:
        self.offset = offset

    def __call__(self) -> float:
        return time.time() + self.offset


class DeliveryCase(PROVIDER.GuardCase, Calls):
    """A real delivery whose repository also holds the journal and a check."""

    def setUp(self) -> None:
        self.open_command()
        super().setUp()
        # Every part measures the same programs with the real probe.
        self.enterContext(mock.patch.object(recovery_runtime, "probe_version", PROBE))
        self.clock = WallClock()
        self.receiver = PROVIDER.FakeReceiver(self.clock)
        self.work = self.world.binding.root
        spec = self.world.binding.spec
        self.task_directory = self.work / ".ai/tasks/todo" / f"task-{Path(spec).stem}"
        self.restore = (self.task_directory / "state.md").read_bytes()
        self.addCleanup(self.clear)
        write(self.task_directory / "state.md", STATE.format(spec=spec))
        self.count = write(self.runtime / "launches", "")
        write(self.work / ".ai/context/runbook.md", "## Commands\n"
              f"test: echo test >> {self.count}\nreusable: test\n")
        self.pin_file = self.runtime / "run.pin.json"
        self.pin = self.done(self.call("pin", self.pin_request(self.runtime), "--pin", self.pin_file))

    def clear(self) -> None:
        (self.task_directory / "state.md").write_bytes(self.restore)
        shutil.rmtree(self.work / ".ai/context", ignore_errors=True)
        for name in ("orchestrail-recovery", "orchestrail-verification"):
            shutil.rmtree(self.world.binding.common_dir / name, ignore_errors=True)

    def new_pin(self, *_: Path, **__: str) -> Json:
        return {}  # The command makes the only pin.

    def grant(self, operation: str = "submit", **changes: Any) -> Json:
        moment = self.clock.offset
        return super().grant(operation, **{"issued_at": now(moment - 3600),
                                           "expires_at": now(moment + 3600), **changes})

    def resume_request(self, **changes: Any) -> Json:
        return super().resume_request(**{"project_id": PROVIDER.PROJECT, "task_id": PROVIDER.TASK,
                                         "policy_generation": known(PROVIDER.POLICY), **changes})

    def common(self, **fields: Any) -> Json:
        part = self.part()
        return {**{name: part[name] for name in (
            "policy_generation", "artifact", "obligations", "repair_budget", "review",
            "cost_reference", "measurements", "purpose", "remaining_reservation")},
            "grant": None, "reason": None, "new_risk": False, **fields}

    def names(self, role: str, **further: str) -> Json:
        return {"project_id": PROVIDER.PROJECT, "task_id": PROVIDER.TASK, "assignment_id": "T-01",
                "role": role, **further}

    def dispatch(self, operation: str = "dispatch-1") -> tuple[int, Json]:
        snapshot = {name: known(digest(name)) for name in recovery_decision.SNAPSHOT_FIELDS
                    if name != "runtime"}
        return self.call("prepare", versioned("recovery_worker_request", self.common(
            identity=self.names("implementer", attempt_id="1", operation_id=operation),
            operation={"type": "worker", "target": "T-01", "payload_digest": digest("order"),
                       "external_reference": unknown()},
            expected_effect=unknown(), snapshot=snapshot)), *self.places())

    def check(self, **changes: Any) -> tuple[int, Json]:
        return self.call("check", versioned("recovery_check_request", self.common(
            identity=self.names("validator"), check="test", ai_dir=None,
            task=str(self.task_directory.relative_to(self.work)), dependencies=[], tools=[],
            policy=[str(self.runtime / "rules")], requirements=[str(self.runtime / "rules")],
            **changes)), *self.places())

    def launches(self) -> int:
        return len(self.count.read_text().split())

    def perform(self, controller: Any, action: str, **request: Any) -> Any:
        """Send one action to the controller as the session program does."""
        answer = PROVIDER.SESSION.dispatch(controller, {"action": action, **request})
        self.hold_lock(controller)
        return answer

    def tracked(self) -> dict[str, str]:
        """Return a digest of every tracked file of the work tree."""
        names = JOURNAL.git("ls-files", "-z", cwd=self.work).split("\0")
        return {name: hashlib.sha256((self.work / name).read_bytes()).hexdigest()
                for name in names if name and (self.work / name).is_file()}


class ProviderTests(DeliveryCase):
    def test_request_that_was_interrupted_at_each_write_stays_visible_and_is_sent_once(self) -> None:
        points: list[tuple[tuple[int, str], str | None]] = [
            ((1, "before"), None), ((1, "after"), "prepared"), ((2, "before"), "prepared"),
            ((2, "after"), "uncertain"), ((0, "never"), "uncertain")]
        for point, state in points:
            with self.subTest(point=point):
                self.world.reset()
                self.receiver = PROVIDER.FakeReceiver(self.clock)
                writes = PROVIDER.Writes(self.world.path, point)
                with self.session() as controller, contextlib.suppress(PROVIDER.Crash), \
                        mock.patch.object(PROVIDER.delivery_state, "replace_durably", writes):
                    answer = self.begin(controller, self.part())
                    self.receiver.fail_next("lost_reply")
                    with contextlib.suppress(PROVIDER.NoReply):
                        self.receiver.submit(answer)
                self.assertEqual(self.states(), [state] if state else [])
                shown = self.resume()
                self.assertEqual([row["state"] for row in self.rows(shown, "provider")], self.states())
                if state is None:
                    continue
                record = self.latest()
                row = self.assert_open(shown, record, "effect_unknown")
                self.assertEqual(row["next_action"], "obtain_read_back_grant")
                allowed = self.grant("read-back")
                documents, printed = self.supplied_to_the_projection(grants=[allowed])
                row, = self.rows(printed, "provider")
                self.assertEqual(row["next_action"], "read_back")
                _, judged = self.call("decide", documents["requests"][0])
                with self.session() as controller:
                    intent, = self.world.record()["pending_provider_effects"].values()
                    decision = controller.authorize_attempt(intent, self.part(grant=allowed))
                    self.assertEqual(judged, decision)
                    self.assert_stopped(self.begin, controller, self.part(), reason="effect_unknown",
                                        key=row["operation_key"])
                self.assertEqual(len(self.receiver.submissions), int(point == (0, "never")))

    def test_unapplied_request_needs_a_new_grant_in_every_part(self) -> None:
        self.unapplied()
        for grants, reason in (([], "grant_missing"), ([self.grant(revoked=True)], "grant_revoked"),
                               ([self.grant()], "retry_authorized")):
            with self.subTest(reason=reason):
                row, = self.rows(self.resume(grants=grants), "provider")
                with self.session() as controller:
                    decision = controller.authorize_attempt(
                        self.world_intent(controller), self.part(grant=grants[0] if grants else None))
                self.assertEqual((row["reason"], decision["reason"]), (reason, reason))
        self.assertEqual(len(self.receiver.submissions), 1)

    def world_intent(self, controller: Any) -> Json:
        """Return the intent that the next request of the planned merge would have."""
        with mock.patch.object(controller, "save_attempt", side_effect=Stopped) as saved, \
                contextlib.suppress(Stopped):
            self.begin(controller, self.part())
        return saved.call_args.args[0]

    def test_records_of_all_writers_join_under_the_one_pin(self) -> None:
        worker = self.done(self.dispatch())["record"]
        check = self.done(self.check())["record"]
        self.request("lost_reply")
        provider = self.latest()

        result = self.resume()

        pin = recovery_runtime._canonical_digest(self.pin)
        for record in (worker, check, provider):
            recovery_decision.validate_record(record)
            self.assertEqual((record["pin"]["value"], record["snapshot"]["runtime"]["value"]),
                             ({"digest": pin, "release": "release-1"}, pin))
        self.assertEqual(result["runtime"]["pin_digest"], pin)
        self.assertEqual({row["operation_key"] for row in result["operations"]},
                         {recovery_decision.operation_key(record["identity"])
                          for record in (worker, check, provider)})
        self.assertEqual([reason for reason in self.reasons(result) if reason.startswith("record")], [])
        self.assertTrue(result["delivery"]["open_intent"])

    def test_changed_profile_stops_every_start_and_keeps_the_read_back(self) -> None:
        self.publish(self.done(self.check()))
        self.assertEqual(self.done(self.check())["action"], "reused")
        answer = self.request("lost_reply")
        merged = self.world.land()
        self.change_runtime()

        self.stopped(self.check(), "runtime_changed")
        self.stopped(self.dispatch(), "runtime_changed")
        with self.session() as controller:
            self.assert_stopped(self.begin, controller, self.part(), reason="effect_unknown",
                                key=answer["operation_key"])
        result = self.resume(grants=[self.grant("read-back")])
        self.assertIn("runtime_changed", self.reasons(result))
        self.assertIn(("read_back", answer["operation_key"]),
                      [(row["action"], row["subject"]) for row in result["next_actions"]])
        with self.session() as controller:
            self.read_back(controller, merged, self.part("read-back"))
        self.assertEqual((self.states(), len(self.receiver.submissions), self.launches()),
                         (["applied"], 1, 1))

    def publish(self, result: Json) -> None:
        """Publish a review with the receipt of a check through the journal fixture."""
        case = JOURNAL.JournalCase()
        case.task = self.task_directory
        case.publish_review(result)

    def test_request_of_another_task_is_not_asked_about(self) -> None:
        self.request("lost_reply")
        documents, printed = self.supplied_to_the_projection(task_id="another-task")
        self.assertEqual(documents["requests"], [])
        row, = self.rows(printed, "provider")
        self.assertEqual((row["pending"], row["reason"]), (True, "effect_without_record"))

    def test_open_request_is_not_settled_by_the_command(self) -> None:
        self.request("lost_reply")
        saved = self.world.path.read_bytes()
        record = self.latest()
        evidence = {"source": "host", "reference": "host/1", "digest": digest("host"),
                    "authoritative": True, "target": record["operation"]["target"],
                    "payload_digest": record["operation"]["payload_digest"],
                    "external_reference": record["operation"]["external_reference"], "observed_at": now()}
        for state in ("applied", "verified-unapplied"):
            self.refused(self.call("settle", versioned("recovery_settlement", {
                "identity": record["identity"], "expected_revision": record["revision"], "state": state,
                "evidence": evidence}), "--work", self.work), 2, "operation-missing")
        self.assertEqual(self.world.path.read_bytes(), saved)

    def test_switch_that_is_turned_off_keeps_the_open_request(self) -> None:
        before = self.tracked()
        answer = self.request("lost_reply")
        saved = self.world.path.read_bytes()
        self.switch("off")

        self.refused(self.call("resume", self.resume_request(), *self.places()), 3, "switched-off")
        with self.session() as controller:
            self.assert_blocked(self.begin, controller)
        self.assertEqual((self.world.path.read_bytes(), self.states()), (saved, ["uncertain"]))
        merged = self.world.land()
        with self.session() as controller:
            self.read_back(controller, merged)
        self.assertEqual((self.states(), len(self.receiver.submissions)), (["applied"], 1))
        self.assertEqual(self.receiver.effects[0]["effect_id"], answer["operation_key"])
        self.assertEqual(self.tracked(), before)


class DeliveryChoiceTests(DeliveryCase):
    """Which delivery record belongs to the task."""

    def setUp(self) -> None:
        super().setUp()
        self.request("lost_reply")
        self.spec = self.world.binding.spec

    def name_specification(self, *values: str) -> None:
        write(self.task_directory / "state.md", STATE.format(spec="\nspec_path: ".join(values)))

    def file_beside(self, abandoned: bool = False, base: str = "another-base", **changes: Any) -> Json:
        """File one more delivery record, and return it."""
        record = {**self.world.record(), **changes}
        record["identity"] = {**record["identity"], "base": base}
        if abandoned:
            proof = {"record_digest": PROVIDER.delivery_state.record_digest(record), "reason": "given up"}
            record["abandonment"] = {
                "schema_version": 1, "identity": record["identity"], **proof,
                "abandoned_at": "2026-01-31T10:00:00Z", "confirmation": {"action": "abandon", **proof},
                "evidence": {"references": [], "gaps": []}}
        name = hashlib.sha256(json.dumps(record["identity"], sort_keys=True,
                                         separators=(",", ":")).encode()).hexdigest()
        path = write(self.world.path.with_name(f"{name}.json"), json.dumps(record))
        self.addCleanup(path.unlink, missing_ok=True)
        return record

    def assert_shown(self) -> None:
        result = self.resume()
        self.assert_open(result, self.latest(), "effect_unknown")
        self.assertTrue(result["delivery"]["open_intent"])
        self.assertNotIn("delivery", {hold["source"] for hold in result["holds"]})

    def assert_unusable(self) -> None:
        """Expect a hold for every role, because the open request may be the one of this task."""
        found, = (hold for hold in self.resume()["holds"] if hold["source"] == "delivery")
        self.assertEqual((found["reason"], found["role"]), ("delivery_refused", None))

    def test_specification_is_found_under_every_name_of_its_path(self) -> None:
        name = Path(self.spec).name
        for value in (self.spec, f"./{self.spec}", self.spec.replace("/", "//"), str(self.work / self.spec),
                      f"docs/../{self.spec}", f".ai/specs/completed/{name}"):
            with self.subTest(path=value):
                self.name_specification(value)
                self.assert_shown()

    def test_specification_that_moved_is_found_by_its_present_path(self) -> None:
        record = self.world.record()
        self.world.write({**record, "spec_current": ".ai/specs/renamed.md"})
        self.name_specification(".ai/specs/renamed.md")
        self.assert_shown()

    def test_name_that_leads_to_no_specification_is_never_a_task_without_delivery(self) -> None:
        for values in ((f"`{self.spec}`",), (f"[spec]({self.spec})",), (f"other/{self.spec}",),
                       (str(self.runtime / "spec.md"),), ("",), (self.spec, ".ai/specs/other.md")):
            with self.subTest(values=values):
                self.name_specification(*values)
                self.assert_unusable()

    def test_name_that_leads_through_a_link_is_never_a_task_without_delivery(self) -> None:
        specs = self.work / ".ai/specs"
        links = {specs / "link.md": Path(self.spec).name, self.work / "specs": ".ai/specs",
                 specs / "dead.md": "nothing.md", specs / "loop.md": "loop.md",
                 specs / "a.md": "b.md", specs / "b.md": "a.md", specs / "round": "round"}
        for link, target in links.items():
            link.symlink_to(target)
            self.addCleanup(link.unlink)
        above = self.runtime / "above"
        above.symlink_to(self.work.parent)
        through = above / self.work.name
        for value in (".ai/specs/link.md", f"specs/{Path(self.spec).name}", ".ai/specs/dead.md",
                      ".ai/specs/loop.md", ".ai/specs/a.md", ".ai/specs/b.md",
                      f".ai/specs/round/{Path(self.spec).name}", str(self.work / ".ai/specs/loop.md"),
                      "specs/../../" + f"{self.work.name}/{self.spec}", str(self.work / ".ai/specs/link.md"),
                      str(through / ".ai/specs/link.md")):
            with self.subTest(path=value):
                self.name_specification(value)
                self.assert_unusable()

    def test_link_above_the_repository_and_another_letter_case_keep_the_delivery(self) -> None:
        above = self.runtime / "above"
        above.symlink_to(self.work.parent)
        self.name_specification(str(above / self.work.name / self.spec))
        self.assert_shown()
        if (self.work / self.spec.upper()).exists():
            self.name_specification(self.spec.upper())
            self.assert_shown()

    def test_other_specification_has_no_delivery(self) -> None:
        other = write(self.work / ".ai/specs/unrelated-change.md", "# Another change\n")
        self.addCleanup(other.unlink)
        self.name_specification(".ai/specs/unrelated-change.md")
        self.assertIn(("delivery_missing", "provider"),
                      [(hold["reason"], hold["role"]) for hold in self.resume()["holds"]])

    def test_abandoned_delivery_does_not_hide_the_present_one(self) -> None:
        self.file_beside(abandoned=True)
        self.assert_shown()

    def test_two_deliveries_of_one_specification_are_not_told_apart(self) -> None:
        for base in ("another-base", "base-b", "base-c"):
            self.file_beside(base=base)
            self.assert_unusable()

    def test_unreadable_place_or_record_is_never_a_missing_delivery(self) -> None:
        place = self.world.path.parent
        mode = place.stat().st_mode & 0o777
        self.addCleanup(place.chmod, mode)
        if os.geteuid() != 0:
            for closed in (0, 0o100, 0o400):
                with self.subTest(mode=oct(closed)):
                    place.chmod(closed)
                    self.assert_unusable()
                    place.chmod(mode)
        saved = place.with_name("saved-delivery")
        place.rename(saved)
        try:
            place.write_text("a file")
            self.assert_unusable()
            place.unlink()
            place.symlink_to(saved)
            self.assert_unusable()
            place.unlink()
        finally:
            place.unlink(missing_ok=True)
            saved.rename(place)
        self.assert_shown()


class ComparisonTests(DeliveryCase):
    make_world = staticmethod(PROVIDER.closure_world)

    def deliver(self, merged: Any, enabled: bool) -> tuple[Any, ...]:
        """Refuse one request and merge with the next one, with or without the recovery path."""
        self.world.reset()
        self.switch("on" if enabled else None)
        receiver = self.receiver = PROVIDER.FakeReceiver(self.clock)
        pull = PROVIDER.asdict(self.world.pull)

        def part(operation: str) -> Json:
            return {"recovery": self.part(operation)} if enabled else {}

        def look() -> None:
            code, answer = self.call("resume", self.resume_request(), *self.places(), "--task",
                                     self.task_directory, "--harness", "claude", "--no-policy")
            self.assertEqual((code, answer["kind"]), (0, "recovery_resume") if enabled
                             else (3, "recovery_refusal"))

        answers = []
        with self.session() as controller:
            for fault in ("refused", "lost_reply"):
                look()
                answer = self.perform(controller, "begin-publication", pull=pull, target_tip=self.world.tip,
                                      policy=self.world.policy(), **part("submit"))
                answers.append(answer)
                if enabled:  # What leaves is exactly what the controller has saved as uncertain.
                    self.assertEqual((self.latest()["state"], recovery_decision.operation_key(
                        self.latest()["identity"])), ("uncertain", answer["operation_key"]))
                receiver.fail_next(fault)
                with contextlib.suppress(PROVIDER.Refused, PROVIDER.NoReply):
                    receiver.submit(answer)
                if fault == "refused":
                    self.perform(controller, "confirm-unapplied", intent=answer["intent"], pull=pull,
                                 target_tip=self.world.tip, provider_outcome="transient-no-effect",
                                 **part("read-back"))
            self.world.publish(merged.merge_commit)
            self.perform(controller, "reconcile-publication", pull=PROVIDER.asdict(merged),
                         target_tip=self.world.tip, **part("read-back"))
            report = controller.report()
        look()
        record = self.world.record()
        self.assertEqual("recovery_operations" in record, enabled)
        record.pop("recovery_operations", None)
        shown = [{name: value for name, value in answer.items()
                  if name not in ("operation_key", "attempt")} for answer in answers]
        received = [(row["intent"], row["outcome"]) for row in receiver.submissions]
        return shown, received, [row["intent"] for row in receiver.effects], report, record

    def test_enabled_and_disabled_path_give_the_same_delivery(self) -> None:
        merged, before = self.world.land(), self.tracked()

        disabled, enabled = self.deliver(merged, False), self.deliver(merged, True)

        self.assertEqual(enabled, disabled)
        self.assertEqual((len(enabled[1]), len(enabled[2]), enabled[3]["outcome"]), (2, 1, "complete"))
        self.assertEqual(self.tracked(), before)


class QuotaTests(DeliveryCase):
    """A merge whose reply was lost while the repair of a leaf still had one slot."""

    def repair_with_one_slot_left(self) -> Any:
        ledger = REPAIR.OutcomeCase()
        self.addCleanup(ledger.doCleanups)
        ledger.fixture()
        ledger.begin("local")
        ledger.save(ledger.book())
        ledger.append(ledger.invoke("dispatch", *ledger.attempt, "--worker-ref", "repair")["line"])
        ledger.params = [*ledger.attempt, "--harness", "claude", *ledger.config]
        ledger.save(ledger.outcome("--worker", "reported"))
        ledger.replace("## Task Analysis", f"spec_path: {self.world.binding.spec}\n\n## Task Analysis")
        return ledger

    def test_newest_classification_counts_and_an_unreadable_one_is_no_missing_one(self) -> None:
        ledger = self.repair_with_one_slot_left()
        self.work = ledger.repo
        first = next((ledger.task / "repairs/classifications").glob("T-01.E1.C*.json"))

        def look() -> tuple[Json, list[str]]:
            with mock.patch.object(recovery_resume, "project", wraps=recovery_resume.project) as joined:
                result = self.resume("--policy", ledger.policy, task=ledger.task)
            (documents,), _ = joined.call_args
            entry = next(row for row in documents["repair"] if row["leaf_id"] == "T-01")
            return entry["classification"]["document"], self.reasons(result)

        self.assertEqual(look()[0], json.loads(first.read_text()))
        for number in (2, 10):
            write(first.with_name(f"T-01.E1.C{number}.json"), json.dumps({"number": number}))
        self.assertEqual(look()[0], {"number": 10})
        write(first.with_name("T-01.E1.C11.json"), "damaged")
        document, reasons = look()
        self.assertIsNotNone(document)
        self.assertIn("classification_refused", reasons)
        self.assertNotIn("classification_missing", reasons)

    def test_lost_merge_is_settled_after_the_quota_with_one_repair_left(self) -> None:
        ledger = self.repair_with_one_slot_left()
        budget = known({"local": {"used": 1, "limit": 1}, "escalated": {"used": 0, "limit": 1}})
        copied = ledger.repo / ".git/orchestrail-delivery" / self.world.path.name
        self.work = ledger.repo

        def look(*grants: Json) -> Json:
            write(copied, self.world.path.read_text())
            return self.resume("--policy", ledger.policy, task=ledger.task, grants=list(grants))

        self.clock.offset = -2 * 3600
        with self.session() as controller:
            answer = self.begin(controller, self.part(repair_budget=budget))
        self.receiver.fail_next("lost_reply")
        with self.assertRaises(PROVIDER.NoReply):
            self.receiver.submit(answer)
        merged = self.world.land()
        state = ledger.state.read_bytes()
        self.clock.offset = 0  # The quota is back, and the grant of the request has ended.

        waiting = look(self.grant("read-back"))
        row = self.assert_open(waiting, self.latest(), "effect_unknown")
        self.assertEqual(row["next_action"], "read_back")
        self.assertEqual(waiting["next_actions"][0]["subject"], answer["operation_key"])
        with self.session() as controller:
            self.read_back(controller, merged, self.part("read-back"))
        settled = look()

        for result in (waiting, settled):
            self.assertEqual([(row["leaf_id"], row["remaining"]) for row in result["repair"]],
                             [("T-01", 1), ("T-02", 0)])
            self.assertEqual(result["repair"][0]["slots"], budget["value"])
            self.assertNotIn("repair_budget_disagrees", self.reasons(result))
        row, = self.rows(settled, "provider")
        self.assertEqual((row["state"], row["pending"]), ("applied", False))
        self.assertEqual((len(self.receiver.submissions), len(self.receiver.effects)), (1, 1))
        self.assertEqual(ledger.state.read_bytes(), state)


# Instructions and guide

def plain(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def section(text: str, heading: str) -> str:
    """Return the text below one heading up to the next one of the same or a higher level."""
    level = len(heading) - len(heading.lstrip("#"))
    found = re.search(rf"^{re.escape(heading)}\n(.*?)(?=^#{{1,{level}}} |\Z)", text,
                      re.MULTILINE | re.DOTALL)
    return found[1] if found else ""


class InstructionTests(unittest.TestCase):
    def assert_statement(self, text: str, *words: str) -> None:
        """Expect one sentence or list item that has all the words."""
        sentences = re.split(r"(?<=\.)\s+|\n- ", text)
        self.assertTrue(any(all(word in plain(sentence) for word in words) for sentence in sentences),
                        f"no statement has {words}")

    def route(self) -> str:
        text = section(WORKFLOW.read_text(encoding="utf-8"), "### Verified recovery")
        self.assertTrue(text, "the workflow has no recovery route")
        return text

    def guard(self) -> str:
        text = section(RULE.read_text(encoding="utf-8"), "## External effects")
        self.assertTrue(text, "the manual rule has no guard for external effects")
        return text

    def test_only_one_section_names_the_command_and_only_for_the_value_on(self) -> None:
        text, route = WORKFLOW.read_text(encoding="utf-8"), self.route()
        rest = text.replace(route, "")
        for name in ("recovery.py", SWITCH):
            self.assertIn(name, route)
            self.assertNotIn(name, rest)
        self.assert_statement(route, "only while", f"`{SWITCH}` is exactly `on`")
        self.assert_statement(route, "every other value", "unset", "empty", "`off`", "unknown",
                              "never invoke it", "unchanged")

    def test_command_is_used_at_entry_worker_creation_and_resume(self) -> None:
        route = self.route()
        self.assert_statement(route, "`pin`", "before the first worker")
        self.assert_statement(route, "`prepare`", "before every spawn")
        self.assert_statement(route, "Spawn only when", "`decision.submission_allowed` is true")
        self.assert_statement(route, "`resume`", "before any mutation")
        self.assert_statement(route, "output is never a grant")
        self.assert_statement(route, "only through the delivery controller")

    def test_reused_check_still_leads_to_the_independent_review(self) -> None:
        self.assert_statement(self.route(), "reused check never replaces the independent review")
        self.assert_statement(self.route(), "verdict", "`evidence: current`", "without a `blocker`")

    def test_usable_evidence_is_never_called_a_passed_check(self) -> None:
        guide = GUIDE.read_text(encoding="utf-8")
        exits = section(guide, "## Actions").partition("### ")[0]
        for name, text in (("route", self.route()), ("exit codes", exits),
                           ("checks", section(guide, "### Run or reuse a check"))):
            with self.subTest(name):
                self.assert_statement(text, "0", "usable evidence", "not", "passed")
        for name, text in (("route", self.route()), ("checks", section(guide, "### Run or reuse a check"))):
            with self.subTest(name):
                self.assert_statement(text, "`command_status`", "nonzero `code`", "is a finding")

    def test_every_form_of_the_command_status_is_described(self) -> None:
        checks = section(GUIDE.read_text(encoding="utf-8"), "### Run or reuse a check")
        forms = {"exit": {"code": 1}, "signal": {"signal": 9}, "start-error": {"detail": "missing"},
                 "aborted": {"label": "unknown"}}
        engine = load_script("scoped_verification_engine")
        for kind, value in forms.items():
            with self.subTest(kind):
                self.assertTrue(engine.valid_status({"kind": kind, **value}))
                self.assertRegex(checks, rf"(?m)^\| `{kind}` with `{next(iter(value))}` \|")
        self.assertRegex(checks, r"(?m)^\| `null` \|")

    def test_missing_decision_leads_to_the_guard_by_hand(self) -> None:
        route = self.route()
        self.assert_statement(route, "Exit 3", "any other unlisted exit code", "not one JSON object",
                              "no decision")
        self.assertIn("contract-checkpoint-manual \u2192 ## External effects", route)
        self.assert_statement(route, "External effects` holds with every value")

    def cases(self) -> dict[str, str]:
        """Return what the guard says for each case."""
        found = re.findall(r"^- \*\*([^*]+):\*\* (.*?)(?=^- |^$)", self.guard(), re.MULTILINE | re.DOTALL)
        return {name: plain(text) for name, text in found}

    def test_guard_holds_on_every_route_for_every_external_effect(self) -> None:
        guard = self.guard()
        self.assert_statement(guard, "push", "pull request creation", "merge", "any other action outside")
        self.assert_statement(guard, "every route", f"every value of `{SWITCH}`")
        self.assert_statement(guard, "Before each external effect", "saved intent", "live state")
        self.assert_statement(guard, "adds no permission", "changes no limit")

    def test_guard_has_one_outcome_for_each_case(self) -> None:
        cases = self.cases()
        self.assertEqual(list(cases), ["No earlier action", "Applied", "Not applied", "Ambiguous"])
        outcomes = {"No earlier action": "Proceed under the present authorization",
                    "Applied": "do not repeat it", "Not applied": "only with a current grant",
                    "Ambiguous": "Issue nothing"}
        for case, text in cases.items():
            with self.subTest(case=case):
                self.assertEqual([outcome for outcome in outcomes.values() if outcome in text],
                                 [outcomes[case]])
                self.assertEqual("**stop**" in text, case == "Ambiguous")

    def test_first_action_needs_no_helper(self) -> None:
        first = self.cases()["No earlier action"]
        self.assertTrue(first.startswith("nothing saved or known names an earlier action on this target"))
        self.assert_statement(first, "unavailable helper alone", "no reason to stop")
        self.assert_statement(first, "Another kind of action after an applied one", "merge after a retarget",
                              "is a first action")

    def test_repetition_needs_proof_and_a_current_grant(self) -> None:
        self.assertTrue(self.cases()["Not applied"].startswith("authoritative evidence proves"))

    def test_ambiguous_action_stops_push_and_pull_request_creation(self) -> None:
        ambiguous = self.cases()["Ambiguous"]
        self.assertTrue(ambiguous.startswith("an earlier action is saved or known"))
        self.assert_statement(ambiguous, "live state does not settle its outcome",
                              "also when the helper is unavailable")
        self.assert_statement(ambiguous, "saved intent that cannot be read", "is ambiguous")
        self.assert_statement(ambiguous, "no push and no pull request creation", "keep the saved intent")
        self.assertIn("<operation>", ambiguous)

    def test_current_grant_is_defined_once(self) -> None:
        guard = self.guard()
        self.assertEqual(guard.count("Current grant:"), 1)
        grant = plain(guard.partition("Current grant:")[2])
        for words in ("live authorization of the running delivery within its attempt limits",
                      "owner's present invocation with its publication flag",
                      "explicit approval of the owner for this repetition"):
            self.assertIn(words, grant)
        self.assert_statement(grant, "only after proven nonapplication", "exact target")
        self.assert_statement(grant, "earlier run, a report or the output of a helper is no current grant")
        self.assert_statement(grant, "delivery controller", "own submit grant")

    def test_guard_keeps_the_limits_of_the_helper(self) -> None:
        guard = self.guard()
        self.assert_statement(guard, "check at most twice")
        self.assert_statement(guard, "no slot is spent twice")


class GuideTests(CommandCase):
    def text(self) -> str:
        self.assertTrue(GUIDE.is_file(), "the guide does not exist")
        return GUIDE.read_text(encoding="utf-8")

    def blocks(self, language: str) -> list[str]:
        return re.findall(rf"^```{language}\n(.*?)^```$", self.text(), re.MULTILINE | re.DOTALL)

    def test_examples_work_as_they_are_written(self) -> None:
        self.pin_file.unlink()
        environment = {name: value for name, value in os.environ.items()
                       if not name.startswith("ORCHESTRAIL_")}
        blocks = self.blocks("bash")
        repeated, = (block for block in blocks if '"$RECOVERY" settle' in block)
        done = subprocess.run(
            ["bash", "-euo", "pipefail", "-c", "\n".join([*blocks, repeated])], cwd=self.repo,
            env={**environment, "ORCHESTRAIL_HOME": str(installed("guide")),
                 "HARNESS": str(self.programs / "harness")}, capture_output=True, timeout=60)

        self.assertEqual((done.returncode, done.stderr), (0, b""), done.stdout)
        printed = [json.loads(line) for line in done.stdout.splitlines()]
        self.assertEqual([document["kind"] for document in printed],
                         ["runtime_pin", "recovery_preparation", "recovery_operation", "recovery_check",
                          "recovery_resume", "recovery_decision", "recovery_operation"])
        _, prepared, settled, check, resumed, decision, again = printed
        self.assertEqual(again, settled)
        self.assertTrue(prepared["decision"]["submission_allowed"])
        self.assertEqual((settled["state"], check["evidence"], decision["decision"]),
                         ("applied", "current", "stop"))
        self.assertNotIn(None, [part["value"] for part in check["record"]["snapshot"].values()])
        self.assertEqual((len(resumed["operations"]), resumed["runtime"]["state"], self.reasons(resumed)),
                         (2, "unchanged", []))
        self.assertEqual(self.launches(), ["test"])

    def test_example_records_are_accepted_by_their_readers(self) -> None:
        found = {document["kind"]: document for document in map(json.loads, self.blocks("json"))}
        self.assertEqual(found.keys(), {"recovery_part", "recovery_grant"})
        PROVIDER.Checkpoints.check_part(found["recovery_part"])
        recovery_decision._validate_grant(found["recovery_grant"])

    def test_every_action_exit_code_and_refusal_is_described(self) -> None:
        text = self.text()
        actions = section(text, "## Actions")
        table = actions.partition("| Exit |")[0]
        self.assertEqual(re.findall(r"^\| `([a-z]+)` \|", table, re.MULTILINE), list(ACTIONS))
        self.assertEqual(re.findall(r"^\| ([0-9]) \|", actions, re.MULTILINE), ["0", "1", "2", "3"])
        for code in (*recovery_records.REFUSALS, "switched-off", "interpreter-unavailable",
                     "part-unavailable", "pin-exists", "failed"):
            self.assertIn(f"`{code}`", actions)

    def test_every_limit_is_named(self) -> None:
        limits = plain(section(self.text(), "## Limits"))
        for words in (("Digests", "never who wrote them"), ("`loaded`", "statement of the calling program"),
                      ("sibling helper file", "counts as loaded"), ("own moment of measurement",),
                      ("detached child", "after the probe"),
                      ("ignores the stop signal", "survive the time limit"),
                      ("Undeterminable inputs", "every run stale", "launch limit"),
                      ("renamed review reference", "new launch budget"),
                      ("after the second look", "one counted check"), ("Only the direct output mode",),
                      ("removed journal row", "another row names it"), ("5,000 operations",), ("64 KiB",),
                      ("slow version probe", "shared lock busy"), ("hard link", "`delivery_missing`"),
                      ("closure proof", "does not read the guarded attempts", "open attempt")):
            for word in words:
                self.assertIn(word, limits)
        text = plain(self.text())
        for words in ("judged without it but uses it up", "active testing policy",
                      "the code, the decision and the operation key",
                      "without a recovery record is settled only without the part",
                      "An open effect stays pending", "Whoever can write the local records",
                      "`policy` and one `requirements` path the inputs count as unknown and nothing is reused",
                      "shows `checkpoint_absent` or `delivery_missing`", "settles workers only",
                      "Only `pin` creates the pin", "Repeat `settle` with the same evidence",
                      "`pin` returns 3 with `not-saved`", "leads through a link inside the repository",
                      "`delivery-session.py` started without `-B`", "Settle every open guarded request before",
                      "stays `uncertain` for good"):
            self.assertIn(words, text)

    def test_guide_is_linked_and_its_links_exist(self) -> None:
        for page, link in (("docs/README.md", "(VERIFIED-RECOVERY.md)"),
                           ("docs/USAGE.md", "(VERIFIED-RECOVERY.md)"),
                           ("scripts/README.md", "(../docs/VERIFIED-RECOVERY.md)")):
            self.assertIn(link, (ROOT / page).read_text(encoding="utf-8"), page)
        index = (ROOT / "scripts/README.md").read_text(encoding="utf-8")
        for name in ("recovery.py", "recovery_decision.py", "recovery_runtime.py", "recovery_records.py",
                     "recovery_resume.py", "recovery_provider_fixture.py", "check-recovery.py"):
            self.assertIn(f"`{name}`", index)
        for target in re.findall(r"\]\(([^)#]+)", self.text()):
            self.assertTrue((GUIDE.parent / target).is_file(), target)


if __name__ == "__main__":
    unittest.main()
