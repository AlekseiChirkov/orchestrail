#!/usr/bin/env python3
"""Offline checks for the private journal of operations and the guarded run of a check.

Most cases use the real verification helper in a disposable repository. The check of that repository
writes one line for each start, so a start is counted where it happens and not where it is reported.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
import contextlib
import copy
import errno
import fcntl
import functools
import hashlib
import importlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from typing import Any
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import atomic_filesystem  # noqa: E402
import recovery_decision  # noqa: E402
import recovery_runtime  # noqa: E402

MODULE = SCRIPTS / "recovery_records.py"
records: Any = importlib.import_module(MODULE.stem) if MODULE.exists() else None

Json = dict[str, Any]

PROJECT, TASK, REVIEW = "project \u00fc", "task-1", "reviews/1"
TASK_DIRECTORY = ".ai/tasks/todo/task-01-demo"
STORE = "orchestrail-recovery"
FIRST = "00000001.json"
RUNBOOK = """## Commands
test:      sh ../check.sh test
lint:      sh ../check.sh lint
typecheck: (none)
reusable: test, lint
"""
CHECK_SCRIPT = """echo "$1" >> ../launches
if [ -f ../act.sh ]; then . ../act.sh; fi
exit 0
"""
FAKE_HELPER = """import importlib.util, sys
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("real_helper", {real!r})
real = importlib.util.module_from_spec(spec)
spec.loader.exec_module(real)
load_engine = {engine}
if __name__ == "__main__":
    with open({calls!r}, "a") as calls:
        calls.write(repr(sys.argv[1:]) + chr(10))
    with open({body!r}) as body:
        exec(body.read())
"""
RESULT_FIELDS = {"schema_version", "kind", "decision", "action", "receipt", "evidence",
                 "command_status", "reuse_refused", "blocker", "record", "open_operation",
                 "independent_review"}

_room: tempfile.TemporaryDirectory[str]
_environment: Any


class Stopped(BaseException):
    """An interruption that no handler of the tested code expects."""


def git(*arguments: str, cwd: Path) -> str:
    return subprocess.run(["git", *arguments], cwd=cwd, check=True, capture_output=True, text=True,
                          timeout=60).stdout


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def setUpModule() -> None:
    """Build one repository that every test gets as a fresh copy at the same place."""
    global _room, _environment
    _room = tempfile.TemporaryDirectory(prefix="recovery-records-",
                                        dir=os.path.realpath(tempfile.gettempdir()))
    room = Path(_room.name)
    home = room / "home"
    home.mkdir()
    kept = {name: value for name, value in os.environ.items()
            if not name.startswith(("GIT_", "ORCHESTRAIL_"))}
    kept.update(HOME=str(home), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                GIT_AUTHOR_EMAIL="fixture@example.invalid",
                GIT_COMMITTER_EMAIL="fixture@example.invalid", ORCHESTRAIL_OUTPUT_CAPTURE="off",
                PYTHONDONTWRITEBYTECODE="1")
    # On macOS the usual program only looks for the real one, which takes most of its time.
    programs = git("--exec-path", cwd=room).strip()
    kept["PATH"] = os.pathsep.join((programs, kept.get("PATH", os.defpath)))
    _environment = mock.patch.dict(os.environ, kept, clear=True)
    _environment.start()
    root = room / "case"
    repo = root / "repo"
    write(repo / ".gitignore", "/ignored/\n/.ai/tasks/*/*/verification/\n")
    write(repo / "src.py", "VALUE = 1\n")
    write(repo / ".ai/context/runbook.md", RUNBOOK)
    write(repo / TASK_DIRECTORY / "state.md", "flow: full\n")
    git("init", "--quiet", "--template=", "--initial-branch=fixture", cwd=repo)
    git("config", "maintenance.auto", "false", cwd=repo)
    git("add", "--", ".", cwd=repo)
    git("commit", "--quiet", "-m", "test: establish fixture", cwd=repo)
    write(repo / "ignored/dependency.txt", "dependency 1\n")
    write(root / "check.sh", CHECK_SCRIPT)
    write(root / "policy.md", "policy 1\n")
    write(root / "requirements.md", "requirements 1\n")
    write(root / "launches", "")
    for name in ("rules", "profile", "tool", "harness"):
        write(root / "runtime" / name, f"{name} 1\n")
    (root / "runtime/current").symlink_to(SCRIPTS)
    shutil.copytree(root, room / "plain", symlinks=True)


def tearDownModule() -> None:
    _environment.stop()
    _room.cleanup()


def known(value: Any) -> Json:
    return {"value": value, "reason": None}


def unknown(reason: str = "not observed") -> Json:
    return {"value": None, "reason": reason}


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def encoded(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            + "\n").encode()


def canonical_digest(value: Any) -> str:
    return hashlib.sha256(encoded(value)[:-1]).hexdigest()


def parts(value: Any) -> set[int]:
    """Return the identity of every object and list inside a JSON value."""
    if not isinstance(value, (dict, list)):
        return set()
    inner = value.values() if isinstance(value, dict) else value
    return {id(value)}.union(*map(parts, inner))


def nested(depth: int) -> list[Any]:
    value: list[Any] = []
    for _ in range(depth):
        value = [value]
    return value


class Unprintable:
    """A value that fails the test as soon as a message contains it."""

    def __repr__(self) -> str:
        raise AssertionError("an unchecked value was formatted")


def contents(root: Path) -> dict[str, tuple[int, bytes]]:
    """Return mode and bytes of everything below a directory without following a link."""
    found = {}
    for path in sorted(root.rglob("*")):
        info = path.lstat()
        data = (os.fsencode(os.readlink(path)) if path.is_symlink()
                else path.read_bytes() if path.is_file() else b"")
        found[str(path.relative_to(root))] = (info.st_mode, data)
    return found


class Clock:
    """Returns a later time with each call, after an action that a test sets for one call."""

    def __init__(self, hour: int = 10) -> None:
        self.hour, self.calls = hour, 0
        self.actions: dict[int, Callable[[], None]] = {}

    def __call__(self) -> str:
        self.calls += 1
        if self.calls in self.actions:
            self.actions[self.calls]()
        return f"2026-01-31T{self.hour:02}:{self.calls // 60:02}:{self.calls % 60:02}.5Z"


class JournalCase(unittest.TestCase):
    """Every test gets the same directory with fresh content, so that its paths stay equal."""

    source = "plain"

    def setUp(self) -> None:
        if records is None:
            self.fail("scripts/recovery_records.py does not exist")
        self.root = Path(_room.name) / "case"
        self.repo = self.root / "repo"
        self.task = self.repo / TASK_DIRECTORY
        self.common = self.repo / ".git"
        self.helper = self.root / "runtime/current/scoped-verification.py"
        self.begin()

    def begin(self, hour: int = 10) -> None:
        shutil.rmtree(self.root, ignore_errors=True)
        shutil.copytree(Path(_room.name) / self.source, self.root, symlinks=True)
        self.versions = {"tool": known("tool 1"), "harness": known("harness 1")}
        self.clock = Clock(hour)
        self.pin = self.new_pin()

    # Runtime

    def probe(self, component: Json) -> Json:
        return dict(self.versions[component["component_id"]])

    def new_pin(self) -> Json:
        locations = {name: self.root / "runtime" / name
                     for name in ("rules", "profile", "tool", "harness")}
        locations["helper"] = self.helper
        if not self.helper.exists():
            return {}
        return recovery_runtime.create_pin(
            [{"component_id": name, "kind": name, "location": str(path)}
             for name, path in locations.items()],
            release="release-1", now="2026-01-31T09:00:00Z", probe=self.probe)

    # Requests

    def common_fields(self, **changes: Any) -> Json:
        return {"policy_generation": known(1),
                "artifact": known({"reference": "artifacts/1", "digest": digest("artifact")}),
                "obligations": [{"obligation_id": "keep-evidence", "role": "validator"}],
                "repair_budget": known({"local": {"used": 1, "limit": 2},
                                        "escalated": {"used": 0, "limit": 1}}),
                "cost_reference": unknown(), "reason": None, "review": known(REVIEW),
                "measurements": {"coverage": unknown(), "duration": unknown(),
                                 "expense_references": []},
                "pin": self.pin, "loaded": {"helper": known(os.path.realpath(self.helper))},
                "grant": None, "purpose": "ordinary", "remaining_reservation": unknown(),
                "new_risk": False, **changes}

    def check_request(self, **changes: Any) -> Json:
        return self.common_fields(**{
            "identity": {"project_id": PROJECT, "task_id": TASK, "assignment_id": "leaf-1",
                         "role": "validator"},
            "task": TASK_DIRECTORY, "ai_dir": None, "check": "test",
            "dependencies": ["ignored/dependency.txt"], "tools": ["../runtime/tool"],
            "policy": ["../policy.md"], "requirements": ["../requirements.md"], **changes})

    def worker_request(self, attempt: str = "attempt-1", **changes: Any) -> Json:
        return self.common_fields(**{
            "identity": self.worker_identity(attempt),
            "operation": {"type": "worker", "target": "leaf-1", "payload_digest": digest("order"),
                          "external_reference": unknown()},
            "expected_effect": known(digest("effect")),
            "snapshot": {name: known(digest(name)) for name in (
                "inputs", "dependencies", "requirements", "policy", "command", "environment")},
            **changes})

    def research(self, target: str) -> Json:
        """Return the changes that make a request research under one submit grant."""
        grant = {"schema_version": 1, "kind": "recovery_grant", "grant_id": "grant-1",
                 "operation": "submit", "project_id": PROJECT, "target": target,
                 "policy_generation": 1, "issued_at": "2026-01-31T09:00:00Z",
                 "expires_at": "2026-01-31T23:00:00Z", "revoked": False,
                 "authority": {"reference": "approvals/1", "digest": digest("approval")}}
        return {"grant": grant, "purpose": "research", "remaining_reservation": known("1")}

    def worker_identity(self, attempt: str = "attempt-1", **changes: str) -> Json:
        return {"project_id": PROJECT, "task_id": TASK, "assignment_id": "leaf-1",
                "role": "implementer", "attempt_id": attempt, "operation_id": "dispatch-1",
                **changes}

    def evidence(self, time: str = "10:30:00", **changes: Any) -> Json:
        return {"source": "host", "reference": "host/1", "digest": digest("host"),
                "authoritative": True, "target": "leaf-1", "payload_digest": digest("order"),
                "external_reference": unknown(), "observed_at": f"2026-01-31T{time}Z", **changes}

    # Calls

    def run_check(self, request: Json | None = None, **options: Any) -> Json:
        return records.run_check(self.repo, self.check_request() if request is None else request,
                                 **{"helper": self.helper, "probe": self.probe,
                                    "clock": self.clock, "lock_seconds": 0, **options})

    def prepare(self, request: Json | None = None, **options: Any) -> Json:
        return records.prepare_operation(
            self.repo, self.worker_request() if request is None else request,
            **{"probe": self.probe, "clock": self.clock, "lock_seconds": 0, **options})

    def settle(self, revision: int, state: str, evidence: Json | None, attempt: str = "attempt-1",
               clock: Any = None) -> Json:
        return records.settle_operation(self.repo, self.worker_identity(attempt), revision, state,
                                        evidence, clock=clock or self.clock, lock_seconds=0)

    def decided(self, **changes: Any) -> tuple[str, str]:
        """Return the decision of a call whose helper cannot start, so that no check runs."""
        with mock.patch.object(sys, "executable", str(self.root / "absent")):
            result = self.run_check(self.check_request(**changes))
        self.assertIn(result["action"], ("none", "not-started"))
        return result["decision"]["decision"], result["decision"]["reason"]

    def operations(self, work: Path | None = None, task_id: str = TASK) -> list[Json]:
        return records.list_operations(work or self.repo, project_id=PROJECT, task_id=task_id)

    def launches(self) -> list[str]:
        return (self.root / "launches").read_text(encoding="utf-8").split()

    def act(self, text: str) -> None:
        """Let the check of the repository do something after its start was counted."""
        write(self.root / "act.sh", text)

    def store(self, task_id: str = TASK) -> Path:
        return self.common / STORE / canonical_digest({"project_id": PROJECT, "task_id": task_id})

    def folder(self, record: Json) -> Path:
        return self.store() / recovery_decision.operation_key(record["identity"])

    def separate(self, call: Callable[[], object]) -> int:
        """Run a call in a process of its own, which exits with 0 for a true answer."""
        process = os.fork()
        if process == 0:
            code = 1
            try:
                write(self.root / "victim", str(os.getpid()))
                code = 0 if call() else 2
            finally:
                os._exit(code)
        return process

    def exit_code(self, process: int) -> int:
        return os.waitstatus_to_exitcode(os.waitpid(process, 0)[1])

    # Expectations

    def assert_result(self, result: Json, decision: str, reason: str, action: str) -> None:
        self.assertEqual(result.keys(), RESULT_FIELDS)
        self.assertEqual((result["decision"]["decision"], result["decision"]["reason"],
                          result["action"]), (decision, reason, action))
        self.assertEqual(result["independent_review"], "required")
        self.assertEqual((result["schema_version"], result["kind"]), (1, "recovery_check"))

    def assert_code(self, code: str, call: Callable[[], object]) -> Any:
        with self.assertRaises(records.JournalRefused) as caught:
            call()
        self.assertEqual(caught.exception.code, code)
        return caught.exception

    def assert_no_child(self) -> None:
        with self.assertRaises(ChildProcessError):
            os.waitpid(-1, os.WNOHANG)

    def publish_review(self, result: Json) -> None:
        """Publish a review record that names the receipt of a check, as the helper reads it."""
        subject: Json = {"base": None, "head": None, "clean": True, "entries": []}
        subject["subject_digest"] = "sha256:" + hashlib.sha256(encoded(subject)).hexdigest()
        recheck = {"prior": None, "minimum_scope": "full-task",
                   "reasons": ["no-prior-record"], "fix_diff": [],
                   "open_findings": [], "rereview": [], "carry_eligible": []}
        review = {
            "schema_version": 1, "kind": "review_record", "level": "task", "step": "contract",
            "scope_key": "task", "seq": 1, "preparation_digest": "sha256:" + digest("preparation"),
            "tier": "standard", "scope": "full-task", "minimum_scope": "full-task",
            "expansion_reasons": ["no-prior-record"], "subject": subject, "recheck": recheck,
            "obligations": [],
            "contract": {"contract_digest": "sha256:" + hashlib.sha256(encoded([])).hexdigest(),
                         "sources": [], "task_contract_hash": None, "packet_digest": None},
            "checks": [{"check": result["record"]["operation"]["target"], "evidence": "usable",
                        "receipt_id": "sha256:" + result["receipt"]["digest"],
                        "command_status": result["command_status"], "action": "executed"}],
            "reviewed_paths": [], "interface_impact": [], "findings": [], "outcomes": [],
            "tdd_audit": {"atomic_tests": None, "outcome": "not-applicable"}, "verdict": None,
            "created_at": "2026-01-31T10:00:00Z"}
        review["record_digest"] = "sha256:" + canonical_digest(review)
        write(self.task / "verification/reviews/task/1.json", encoded(review).decode())


class PublishedCase(JournalCase):
    """Starts after one check has passed and a review with its receipt is published."""

    def setUp(self) -> None:
        super().setUp()
        published = Path(_room.name) / "published"
        if not published.exists():
            result = self.run_check()
            self.assert_result(result, "rerun", "receipt_missing", "executed")
            self.publish_review(result)
            shutil.copytree(self.root, published, symlinks=True)
        self.source = "published"
        self.begin(11)


class ReuseTests(PublishedCase):
    def test_unchanged_published_check_is_reused_without_a_start(self) -> None:
        for review in (REVIEW, "reviews/2"):
            with self.subTest(review=review):
                result = self.run_check(self.check_request(review=known(review)))

                self.assert_result(result, "reuse", "receipt_current", "reused")
                self.assertEqual(self.launches(), ["test"])
                self.assertEqual(result["evidence"], "current")
                self.assertEqual(result["decision"]["reference"], result["receipt"]["reference"])
                self.assertTrue((self.common / result["receipt"]["reference"]).is_file())
                self.assertEqual(result["command_status"], {"kind": "exit", "code": 0})
                self.assertIsNone(result["blocker"])
                self.assertIsNone(result["open_operation"])
                self.assertNotIn("verdict", result)

    def test_reuse_uses_no_launch_of_the_review(self) -> None:
        for _ in range(3):
            self.assert_result(self.run_check(), "reuse", "receipt_current", "reused")
        write(self.root / "policy.md", "policy 2\n")

        self.assert_result(self.run_check(), "rerun", "snapshot_changed", "executed")
        self.assertEqual(self.launches(), ["test", "test"])

    def test_receipt_without_a_published_review_is_not_reused(self) -> None:
        shutil.rmtree(self.task / "verification")

        self.assert_result(self.run_check(), "rerun", "receipt_refused", "executed")
        self.assertEqual(self.launches(), ["test", "test"])

    def test_every_changed_input_starts_one_fresh_check_within_the_limit(self) -> None:
        def pin_again() -> None:
            self.pin = self.new_pin()

        def change_tool() -> None:
            write(self.root / "runtime/tool", "tool 2\n")
            pin_again()

        def change_profile() -> None:
            write(self.root / "runtime/profile", "profile 2\n")
            pin_again()

        changes: dict[str, Callable[[], object]] = {
            "tracked file": lambda: write(self.repo / "src.py", "VALUE = 2\n"),
            "ignored file": lambda: write(self.repo / "ignored/dependency.txt", "dependency 2\n"),
            "tool": change_tool,
            "policy": lambda: write(self.root / "policy.md", "policy 2\n"),
            "requirement": lambda: write(self.root / "requirements.md", "requirements 2\n"),
            "command": lambda: write(self.repo / ".ai/context/runbook.md",
                                     RUNBOOK.replace("check.sh test", "check.sh test more")),
            "other pin": change_profile}
        for name, change in changes.items():
            with self.subTest(changed=name):
                self.begin(11)
                change()

                self.assert_result(self.run_check(), "rerun", "snapshot_changed", "executed")
                self.assertEqual(self.launches(), ["test", "test"])
        stopped = self.run_check()
        self.assert_result(stopped, "stop", "launch_limit", "none")
        self.assertEqual(stopped["blocker"], "launch_limit")
        self.assertNotIn("verdict", stopped)
        self.assertEqual(self.launches(), ["test", "test"])

    def test_changed_environment_or_policy_generation_prevents_reuse(self) -> None:
        with mock.patch.dict(os.environ, FURTHER_SETTING="1"):
            self.assertEqual(self.decided(), ("rerun", "snapshot_changed"))
        self.assertEqual(self.decided(review=known("reviews/2"), policy_generation=known(2)),
                         ("rerun", "snapshot_changed"))

    def test_tool_or_declared_file_of_the_same_bytes_elsewhere_is_a_change(self) -> None:
        shutil.copy(self.root / "runtime/tool", self.root / "runtime/other-tool")
        self.assertEqual(self.decided(tools=["../runtime/other-tool"]),
                         ("rerun", "snapshot_changed"))

    def test_input_that_cannot_be_determined_prevents_reuse(self) -> None:
        cases: dict[str, Json] = {
            "missing file": {"dependencies": ["ignored/dependency.txt", "ignored/absent"]},
            "missing tool": {"tools": ["../runtime/absent"]},
            "tool that is not found": {"tools": ["no-such-program-here"]},
            "no policy named": {"policy": []}, "no requirement named": {"requirements": []},
            "unknown policy generation": {"policy_generation": unknown()}}
        for name, changes in cases.items():
            with self.subTest(case=name):
                self.assertEqual(self.decided(review=known(name), **changes),
                                 ("rerun", "snapshot_unknown"))
                saved = self.operations()[-1]
                facts = [*saved["snapshot"].values(), saved["policy_generation"]]
                reason, = (fact["reason"] for fact in facts if fact["value"] is None)
                self.assertTrue(reason)

    def withdraw_the_review(self) -> None:
        shutil.rmtree(self.task / "verification")

    def run_with_a_late_withdrawal(self) -> Json:
        """Withdraw the review after the last look, so that the helper starts the check itself."""
        start = subprocess.Popen

        def late(command: Any, *arguments: Any, **options: Any) -> Any:
            if "--reuse" in command:
                self.withdraw_the_review()
            return start(command, *arguments, **options)

        with mock.patch.object(subprocess, "Popen", late):
            return self.run_check()

    def test_receipt_or_input_that_changes_after_the_decision_starts_nothing(self) -> None:
        real = recovery_decision.decide
        for name, change in (
                ("receipt", self.withdraw_the_review),
                ("input", lambda: write(self.repo / "ignored/dependency.txt", "dependency 2\n"))):
            def change_after(asked: Json, change: Callable[[], object] = change) -> Json:
                answer = real(asked)
                if answer["decision"] == "reuse":
                    change()
                return answer

            with self.subTest(changed=name):
                self.begin(11)
                with mock.patch.object(records, "decide", change_after):
                    result = self.run_check()

                self.assert_result(result, "reuse", "receipt_current", "not-started")
                self.assertEqual((result["blocker"], result["receipt"], result["evidence"]),
                                 ("receipt-exchanged", None, None))
                self.assertEqual(result["record"]["state"], "verified-unapplied")
                self.assertEqual(self.launches(), ["test"])
                self.assertEqual(self.run_check()["action"], "executed")

    def test_check_that_the_helper_starts_in_spite_of_the_decision_is_counted(self) -> None:
        result = self.run_with_a_late_withdrawal()
        self.assert_result(result, "reuse", "receipt_current", "executed")
        self.assertEqual((result["record"]["state"], result["reuse_refused"]),
                         ("applied", ["not-referenced"]))

        self.assertEqual(self.decided(), ("stop", "launch_limit"))
        self.assertEqual(self.launches(), ["test", "test"])

    def test_start_beyond_the_limit_is_a_blocker_and_never_evidence(self) -> None:
        self.publish_review(self.run_check(self.check_request(new_risk=True)))

        result = self.run_with_a_late_withdrawal()

        self.assertEqual(self.launches(), ["test"] * 3)
        self.assert_result(result, "stop", "launch_limit", "executed")
        self.assertEqual((result["blocker"], result["evidence"]), ("launch_limit", "stale"))
        self.publish_review(result)
        self.assert_result(self.run_check(), "stop", "launch_limit", "none")
        self.assertEqual(self.decided(review=known("reviews/2")), ("rerun", "receipt_refused"))

    def test_input_that_changes_during_a_reuse_gives_no_current_evidence(self) -> None:
        start, receipt = subprocess.Popen, self.operations()[0]["evidence"]
        answer = {"ok": True, "subcommand": "run", "check": "test", "action": "reused",
                  "receipt_id": "sha256:" + receipt["digest"],
                  "receipt_path": str(self.common / receipt["reference"]),
                  "command_status": {"kind": "exit", "code": 0}, "evidence": "usable",
                  "reuse_refused": []}
        for name in ("policy.md", "requirements.md", "repo/ignored/dependency.txt",
                     "runtime/profile", "runtime/tool"):
            path = self.root / name
            before = path.read_text(encoding="utf-8")

            def late(command: Any, path: Path = path, **options: Any) -> Any:
                """Change the input and give the recorded answer of the helper."""
                if "--reuse" not in command:
                    return start(command, **options)
                write(path, "changed\n")
                os.write(options["stdout"], encoded(answer))
                return start(["true"])

            with self.subTest(changed=name):
                with mock.patch.object(subprocess, "Popen", late):
                    result = self.run_check()
                write(path, before)

                self.assert_result(result, "reuse", "receipt_current", "reused")
                self.assertEqual((result["evidence"], result["record"]["state"]),
                                 ("stale", "verified-unapplied"))

    def test_check_that_is_no_longer_declared_as_reusable_is_not_reused(self) -> None:
        write(self.root / "other/context/runbook.md",
              RUNBOOK.replace("reusable: test, lint", "reusable: lint"))
        self.assertEqual(self.decided(ai_dir="../other"), ("rerun", "receipt_refused"))

    def test_new_risk_refuses_reuse_and_widens_the_review(self) -> None:
        result = self.run_check(self.check_request(new_risk=True))

        self.assert_result(result, "rerun", "new_risk", "executed")
        self.assertEqual(result["decision"]["review_scope"], "full")
        self.assertEqual(self.launches(), ["test", "test"])

    def test_damaged_receipt_leads_to_a_fresh_run_with_full_scope(self) -> None:
        path = self.common / self.operations()[0]["evidence"]["reference"]
        path.write_bytes(path.read_bytes().replace(b'"code":0', b'"code":1'))
        damaged = path.read_bytes()

        result = self.run_check()

        self.assert_result(result, "rerun", "receipt_damaged", "executed")
        self.assertEqual(result["decision"]["review_scope"], "full")
        self.assertEqual(self.launches(), ["test", "test"])
        self.assertEqual(path.read_bytes(), damaged)

    def test_conflicting_receipt_is_supplied_as_conflicting(self) -> None:
        path = self.common / self.operations()[0]["evidence"]["reference"]
        other = json.loads(path.read_bytes())
        other["command_status"] = {"kind": "exit", "code": 1}
        del other["receipt_id"]
        other["receipt_id"] = "sha256:" + canonical_digest(other)
        target = path.with_name(other["receipt_id"][7:] + ".json")
        target.write_bytes(encoded(other))
        target.chmod(0o600)

        self.assertEqual(self.decided(), ("rerun", "receipt_conflicting"))

    def test_receipt_from_before_the_journal_stays_and_leads_to_a_fresh_run(self) -> None:
        receipts = self.common / "orchestrail-verification/receipts"
        before = contents(receipts)
        shutil.rmtree(self.common / STORE)

        result = self.run_check()

        self.assert_result(result, "rerun", "snapshot_unknown", "executed")
        self.assertEqual(self.launches(), ["test", "test"])
        after = contents(receipts)
        self.assertEqual({name: after[name] for name in before}, before)


class PrintedCase(JournalCase):
    """Uses a helper that starts no check and prints a chosen text."""

    # The engine that this process has already loaded is the same one and saves time.
    engine = ("lambda: sys.modules.get('_orchestrail_scoped_verification_engine')"
              " or real.load_engine()")

    def setUp(self) -> None:
        super().setUp()
        self.helper = write(self.root / "fake/scoped-verification.py", FAKE_HELPER.format(
            real=str(SCRIPTS / "scoped-verification.py"), calls=str(self.root / "calls"),
            body=str(self.root / "body.py"), engine=self.engine))
        self.pin = self.new_pin()

    def answer(self, **changes: Any) -> Json:
        return {"ok": True, "subcommand": "run", "check": "test", "action": "executed",
                "receipt_id": "sha256:" + digest("receipt"),
                "receipt_path": f"/receipts/{digest('inputs')}/{digest('receipt')}.json",
                "command_status": {"kind": "exit", "code": 0}, "evidence": "usable",
                "reusable": True, "not_reusable_reasons": [], "reuse_refused": ["no-receipt"],
                "stdout_path": None, "stderr_path": None, "output_reference": None, **changes}

    def refusal(self, **changes: Any) -> Json:
        return {"ok": False, "subcommand": "run", "error": "disabled", "detail": "off", **changes}

    def body(self, output: bytes, code: int = 0) -> None:
        write(self.root / "body.py", f"sys.stdout.buffer.write({output!r})\n"
                                     f"sys.stdout.buffer.flush()\nraise SystemExit({code})\n")

    def judge(self, output: bytes, code: int = 0, review: str = REVIEW) -> Json:
        self.body(output, code)
        return self.run_check(self.check_request(review=known(review)))

    def calls(self) -> list[str]:
        path = self.root / "calls"
        return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


class CounterTests(PrintedCase):
    """Uses a helper that only counts a start and reports a passed check."""

    def setUp(self) -> None:
        super().setUp()
        write(self.root / "body.py", "import json\n"
              "check = sys.argv[sys.argv.index('--check') + 1]\n"
              f"with open({str(self.root / 'launches')!r}, 'a') as launches:\n"
              "    launches.write(check + chr(10))\n"
              f"print(json.dumps({self.answer()!r} | {{'check': check}}))\n")

    def change_inputs(self, number: int) -> None:
        write(self.repo / "ignored/dependency.txt", f"changed {number}\n")

    def test_changes_count_for_the_review_and_launches_for_each_check(self) -> None:
        lint = self.check_request(check="lint")
        self.assert_result(self.run_check(), "rerun", "receipt_missing", "executed")
        self.assert_result(self.run_check(lint), "rerun", "receipt_missing", "executed")
        self.change_inputs(1)
        self.assertEqual(self.run_check()["action"], "executed")
        self.assertEqual(self.run_check(lint)["action"], "executed")
        self.assertEqual(self.launches(), ["test", "lint", "test", "lint"])
        self.change_inputs(2)
        for check in ("test", "lint", "typecheck"):
            with self.subTest(check=check):
                result = self.run_check(self.check_request(check=check))
                self.assert_result(result, "stop", "inputs_changed_again", "none")
                self.assertEqual(result["blocker"], "inputs_changed_again")
        self.assertEqual(len(self.launches()), 4)

    def test_change_back_to_the_first_inputs_is_a_second_change(self) -> None:
        self.run_check()
        self.change_inputs(1)
        self.run_check()
        write(self.repo / "ignored/dependency.txt", "dependency 1\n")

        self.assert_result(self.run_check(self.check_request(check="lint")), "stop",
                           "inputs_changed_again", "none")

    def test_input_that_stays_unknown_is_no_change_and_hides_none(self) -> None:
        no_policy = {"policy": []}
        self.run_check()
        self.assertEqual(self.run_check(self.check_request(**no_policy))["action"], "executed")
        self.assertEqual(self.run_check(self.check_request(check="lint", **no_policy))["action"],
                         "executed")
        write(self.root / "policy.md", "policy 2\n")
        self.assertEqual(self.run_check(self.check_request(check="lint"))["action"], "executed")

        with mock.patch.dict(os.environ, FURTHER_SETTING="1"):
            self.assert_result(self.run_check(self.check_request(check="typecheck")), "stop",
                               "inputs_changed_again", "none")

    def test_other_role_shares_the_limit_and_other_review_and_task_do_not(self) -> None:
        self.run_check()
        identity = self.check_request()["identity"]
        other_role = self.check_request(identity={**identity, "role": "reviewer",
                                                  "assignment_id": "leaf-2"})
        self.assertEqual(self.run_check(other_role)["action"], "executed")
        for request in (other_role, self.check_request()):
            self.assert_result(self.run_check(request), "stop", "launch_limit", "none")

        for request in (self.check_request(review=known("reviews/2")),
                        self.check_request(identity={**identity, "task_id": "task-2"})):
            self.assertEqual(self.run_check(request)["action"], "executed")
        self.assertEqual(len(self.launches()), 4)
        first, second, _ = (record["identity"] for record in self.operations())
        self.assertEqual(first["operation_id"], second["operation_id"])
        self.assertEqual((first["attempt_id"][-2:], second["attempt_id"][-2:]), (".1", ".2"))

    def test_policy_generation_is_an_input_of_the_review(self) -> None:
        for generation in (1, 2):
            self.assertEqual(self.run_check(self.check_request(
                policy_generation=known(generation)))["action"], "executed")
        self.assert_result(self.run_check(self.check_request(policy_generation=known(3))), "stop",
                           "inputs_changed_again", "none")

    def test_instructions_outside_of_the_work_tree_are_an_input_of_the_review(self) -> None:
        for number, check in enumerate(("test", "lint", "typecheck")):
            write(self.root / "other/context/runbook.md", RUNBOOK + f"note: {number}\n")
            result = self.run_check(self.check_request(check=check, ai_dir="../other"))
        self.assert_result(result, "stop", "inputs_changed_again", "none")

    def test_grant_that_is_used_during_the_measurement_allows_no_second_start(self) -> None:
        research, inner = self.research("test"), []

        def use_the_grant(component: Json) -> Json:
            if not inner:
                inner.append(None)
                inner[0] = self.run_check(self.check_request(review=known("reviews/2"),
                                                             **research))
            return self.probe(component)

        outer = self.run_check(self.check_request(**research), probe=use_the_grant)

        self.assertEqual(inner[0]["action"], "executed")
        self.assert_result(outer, "stop", "grant_used", "none")
        self.assertEqual((outer["blocker"], self.launches()), ("grant_used", ["test"]))
        self.assertEqual(self.operations(), [inner[0]["record"]])

    def test_only_one_of_several_processes_may_use_a_grant(self) -> None:
        research, waiting = self.research("test"), self.root / "waiting"
        waiting.mkdir()

        def wait_for_all(component: Json) -> Json:
            (waiting / str(os.getpid())).touch()
            deadline = time.monotonic() + 60
            while len(list(waiting.iterdir())) < 3 and time.monotonic() < deadline:
                time.sleep(0.005)
            return self.probe(component)

        def check(number: int) -> Callable[[], object]:
            request = self.check_request(review=known(f"reviews/{number}"), **research)
            return lambda: self.run_check(
                request, probe=wait_for_all, lock_seconds=60,
                clock=lambda: f"2026-01-31T10:00:00.{time.monotonic_ns():020}Z")[
                    "action"] == "executed"

        processes = [self.separate(check(number)) for number in range(3)]
        codes = [self.exit_code(process) for process in processes]

        self.assertEqual((sorted(codes), self.launches()), ([0, 2, 2], ["test"]))
        self.assertEqual(len(self.operations()), 1)


class RunTests(JournalCase):
    def test_failed_check_is_a_result_and_uses_its_launch(self) -> None:
        self.act("exit 3")
        result = self.run_check()

        self.assert_result(result, "rerun", "receipt_missing", "executed")
        self.assertEqual(result["command_status"], {"kind": "exit", "code": 3})
        self.assertEqual((result["record"]["state"], result["blocker"]), ("applied", None))
        self.run_check()
        self.assert_result(self.run_check(), "stop", "launch_limit", "none")

    def test_inputs_that_change_during_the_run_give_no_current_evidence(self) -> None:
        for name, target in (("tracked", "src.py"), ("ignored", "ignored/dependency.txt")):
            with self.subTest(file=name):
                self.begin()
                before = (self.repo / target).read_text(encoding="utf-8")
                self.act(f"echo changed > {target}")
                result = self.run_check()
                self.assert_result(result, "rerun", "receipt_missing", "executed")
                self.assertEqual(result["evidence"], "stale")
                self.publish_review(result)
                write(self.repo / target, before)
                self.act("")

                self.assert_result(self.run_check(), "rerun", "receipt_refused", "executed")
                self.assertEqual(self.launches(), ["test", "test"])

    def test_answer_that_wrongly_denies_the_start_is_uncertain(self) -> None:
        second = self.root / "second"
        git("worktree", "add", "--quiet", "--detach", str(second), cwd=self.repo)
        self.act(f"mv {TASK_DIRECTORY} ../aside; ln -s {second}/{TASK_DIRECTORY} {TASK_DIRECTORY}")

        result = self.run_check()

        answer = json.loads((self.folder(result["record"]) / "answer.json").read_bytes())
        self.assertEqual((answer["started"], self.launches()), (False, ["test"]))
        self.assert_result(result, "stop", "launch_uncertain", "unknown")
        self.assertEqual(result["record"]["state"], "uncertain")

    def test_check_comes_from_the_named_instruction_directory(self) -> None:
        write(self.root / "other/context/runbook.md", RUNBOOK.replace("check.sh test",
                                                                      "check.sh other"))
        result = self.run_check(self.check_request(ai_dir="../other"))

        self.assertEqual((result["action"], result["evidence"]), ("executed", "current"))
        self.assertEqual(self.launches(), ["other"])
        write(self.root / "other/context/runbook.md", RUNBOOK)
        self.assertEqual(self.run_check(self.check_request(ai_dir="../other"))["action"],
                         "executed")
        self.assertNotEqual(*(record["snapshot"]["command"] for record in self.operations()))

    def test_check_without_a_command_uses_no_launch(self) -> None:
        result = self.run_check(self.check_request(check="typecheck"))

        self.assertEqual((result["action"], result["blocker"]), ("not-started", "check-undefined"))
        self.assertEqual(result["record"]["state"], "verified-unapplied")
        self.assertIsNone(result["open_operation"])
        self.assertIsNone(result["receipt"])


class InterruptionTests(JournalCase):
    def stop(self) -> None:
        raise Stopped

    def assert_open_and_stopped(self, launches: list[str]) -> None:
        """The open operation is readable, and no check of its review starts."""
        saved, = self.operations()
        self.assertIn(saved["state"], ("prepared", "uncertain"))
        self.assertEqual(saved["artifact"]["value"]["reference"], "artifacts/1")
        self.assertEqual(saved["obligations"][0]["obligation_id"], "keep-evidence")
        key = recovery_decision.operation_key(saved["identity"])
        for check in ("test", "lint"):
            result = self.run_check(self.check_request(check=check))
            self.assert_result(result, "stop", "launch_uncertain", "none")
            self.assertEqual((result["blocker"], result["open_operation"],
                              result["decision"]["operation_key"]),
                             ("launch_uncertain", key, key))
        self.assertEqual(self.launches(), launches)

    def test_intent_is_saved_before_the_check_starts(self) -> None:
        self.act(f"cp -R .git/{STORE} ../seen")
        self.run_check()

        path, = (path for path in (self.root / "seen").rglob("0*.json")
                 if path.name.startswith("0000"))
        seen = json.loads(path.read_bytes())
        recovery_decision.validate_record(seen)
        self.assertEqual((path.name, seen["state"], seen["operation"]["type"]),
                         (FIRST, "prepared", "check"))

    def test_interruption_before_the_start_stops_the_review(self) -> None:
        start = subprocess.Popen

        def interrupted(command: Any, *arguments: Any, **options: Any) -> Any:
            if "run" in command:
                raise Stopped
            return start(command, *arguments, **options)

        with mock.patch.object(subprocess, "Popen", interrupted), self.assertRaises(Stopped):
            self.run_check()

        self.assert_open_and_stopped([])

    def test_interrupted_caller_leaves_no_process_and_an_open_operation(self) -> None:
        def handle(*_: Any) -> None:
            raise Stopped

        self.act("trap 'echo asked > ../asked; exit 0' TERM\n"
                 f"kill -USR1 {os.getpid()}; for _ in $(seq 600); do sleep 0.05; done")
        previous = signal.signal(signal.SIGUSR1, handle)
        try:
            with self.assertRaises(Stopped):
                self.run_check()
        finally:
            signal.signal(signal.SIGUSR1, previous)

        self.assertTrue((self.root / "asked").exists(), "the check was not asked to end")
        self.assert_no_child()
        self.assert_open_and_stopped(["test"])

    def test_crash_during_the_check_without_an_answer_stops_the_review(self) -> None:
        self.act('kill -9 "$PPID" "$(cat ../victim)"')

        self.assertEqual(self.exit_code(self.separate(self.run_check)), -signal.SIGKILL)
        self.clock = Clock(11)

        self.assert_open_and_stopped(["test"])
        self.act("")
        other = self.run_check(self.check_request(review=known("reviews/2"), check="lint"))
        self.assertEqual(other["action"], "executed")

    def test_answer_after_a_crash_of_the_caller_belongs_to_its_own_attempt(self) -> None:
        self.act('kill -9 "$(cat ../victim)"')
        self.assertEqual(self.exit_code(self.separate(self.run_check)), -signal.SIGKILL)
        self.act("")
        self.clock = Clock(11)

        # The helper goes on without its caller and holds the lock until it has answered.
        result = self.run_check(lock_seconds=60)

        first, second = self.operations()
        self.assertEqual((first["state"], second["state"]), ("applied", "applied"))
        self.assertEqual(self.launches(), ["test", "test"])
        self.assertEqual(result["record"]["lineage"],
                         recovery_decision.operation_key(first["identity"]))
        self.assert_result(self.run_check(), "stop", "launch_limit", "none")

    def interrupt_the_settlement(self) -> str:
        """Interrupt a call after the end of its check, publish a review, and return the receipt."""
        self.clock.actions[2] = self.stop
        with self.assertRaises(Stopped):
            self.run_check()
        saved, = self.operations()
        self.assertEqual(saved["state"], "prepared")
        receipt = next((self.common / "orchestrail-verification/receipts").rglob("*.json")).stem
        self.publish_review({"record": saved, "receipt": {"digest": receipt},
                             "command_status": {"kind": "exit", "code": 0}})
        return receipt

    def test_interruption_between_the_end_and_the_settlement_loses_nothing(self) -> None:
        receipt = self.interrupt_the_settlement()

        result = self.run_check()

        self.assert_result(result, "reuse", "receipt_current", "reused")
        self.assertEqual(result["receipt"]["digest"], receipt)
        self.assertEqual(self.launches(), ["test"])

    def test_changed_inputs_after_an_interruption_do_not_become_current(self) -> None:
        self.interrupt_the_settlement()
        write(self.repo / "ignored/dependency.txt", "dependency 2\n")

        self.assert_result(self.run_check(), "rerun", "receipt_refused", "executed")
        self.assertEqual(self.launches(), ["test", "test"])

    def test_failed_save_starts_nothing_and_leaves_no_intent(self) -> None:
        def full(*_: Any) -> None:
            raise OSError(errno.ENOSPC, "no space")

        for name in ("install_publication_file", "open_publication_file"):
            for call in (self.run_check, self.prepare):
                with self.subTest(step=name, call=call.__name__):
                    with mock.patch.object(atomic_filesystem, name, full):
                        self.assert_code("not-saved", call)
                    self.assertEqual(self.operations(), [])
        self.assertEqual(self.launches(), [])

        self.assertEqual(self.run_check()["action"], "executed")
        self.assertTrue(self.prepare()["decision"]["submission_allowed"])

    def test_leftover_of_an_interrupted_publication_is_no_record(self) -> None:
        first = self.prepare()["record"]
        leftover = self.folder(first) / (".record-" + "0" * 32 + ".tmp")
        leftover.touch(0o600)
        self.assertEqual(self.operations(), [first])

        leftover.write_bytes(b"{")
        self.assert_code("store-damaged", self.operations)

    def test_reader_beside_a_writer_sees_no_damage(self) -> None:
        self.run_check()
        listed = os.listdir

        def before_the_intent(path: Any) -> list[str]:
            return [name for name in listed(path) if name != FIRST and not name.startswith("0000")]

        def with_a_vanished_file(path: Any) -> list[str]:
            left = [".record-" + "0" * 32 + ".tmp"] if FIRST in listed(path) else []
            return [*listed(path), *left]

        saved = self.operations()
        with mock.patch.object(os, "listdir", before_the_intent):
            self.assertEqual(self.operations(), [])
        with mock.patch.object(os, "listdir", with_a_vanished_file):
            self.assertEqual(self.operations(), saved)

    def test_interruption_after_the_settlement_loses_nothing(self) -> None:
        install, saved = atomic_filesystem.install_publication_file, []

        def interrupted(*arguments: Any) -> None:
            install(*arguments)
            saved.append(arguments[2])
            if len(saved) == 2:
                raise Stopped

        with mock.patch.object(atomic_filesystem, "install_publication_file", interrupted), \
                self.assertRaises(Stopped):
            self.run_check()

        record, = self.operations()
        self.assertEqual((record["state"], record["revision"]), ("applied", 2))
        self.assert_result(self.run_check(), "rerun", "receipt_refused", "executed")
        self.assert_result(self.run_check(), "stop", "launch_limit", "none")
        self.assertEqual(self.launches(), ["test", "test"])

    def test_new_process_reads_the_intent_of_a_worker(self) -> None:
        def crash_after_the_save() -> object:
            self.prepare()
            os.kill(os.getpid(), signal.SIGKILL)
            return None

        self.assertEqual(self.exit_code(self.separate(crash_after_the_save)), -signal.SIGKILL)

        saved, = self.operations()
        self.assertEqual(saved["identity"], self.worker_identity())
        self.assertEqual((saved["state"], saved["artifact"]["value"]["reference"]),
                         ("prepared", "artifacts/1"))
        self.assertEqual(saved["obligations"], self.worker_request()["obligations"])
        self.clock = Clock(11)
        again = self.prepare()
        self.assertEqual((again["decision"]["reason"], again["decision"]["submission_allowed"]),
                         ("effect_unknown", False))
        self.assertEqual(again["record"], saved)


class AnswerTests(PrintedCase):
    """What the answer of the helper proves about an attempt.

    No test here changes an input, so the first repository and inputs of the real engine are kept.
    """

    engine = "lambda: sys.modules['recorded_engine']"

    @classmethod
    def setUpClass(cls) -> None:
        loader = importlib.util.spec_from_file_location(
            "_recorded", SCRIPTS / "scoped_verification_engine.py")
        assert loader is not None and loader.loader is not None
        engine: Any = importlib.util.module_from_spec(loader)
        patched = mock.patch.dict(sys.modules, {"_recorded": engine, "recorded_engine": engine})
        patched.start()
        cls.addClassCleanup(patched.stop)
        with mock.patch.object(sys, "dont_write_bytecode", True):
            loader.loader.exec_module(engine)
        inputs, kept = engine.check_inputs, functools.cache(engine.Repository)
        found: list[Any] = []

        def check_inputs(*arguments: Any) -> Any:
            found[:] = found or [inputs(*arguments)]
            return found[0]

        engine.Repository, engine.check_inputs = kept, check_inputs

    def test_only_a_proven_end_or_a_proven_refusal_settles_the_attempt(self) -> None:
        applied, unapplied = ("applied", "executed"), ("verified-unapplied", "not-started")
        ended, unread = ("uncertain", "executed"), ("uncertain", "unknown")
        cases: dict[str, tuple[Any, int, tuple[str, str]]] = {
            "passed": (self.answer(), 0, applied),
            "failed check": (self.answer(command_status={"kind": "exit", "code": 1}), 0, applied),
            "refused before the start": (self.refusal(started=False), 4, unapplied),
            "start error": (self.answer(command_status={"kind": "start-error", "detail": "x"},
                                        evidence="unusable"), 0, unapplied),
            "reuse that nobody asked for": (self.answer(action="reused"), 0,
                                            ("verified-unapplied", "reused")),
            "refused for an unreadable state": (
                self.refusal(error="state-unreadable", started=False), 2, unread),
            "interrupted without a start": (
                self.refusal(error="interrupted", started=False), 4, unread),
            "refused for another reason": (
                self.refusal(error="other", started=False), 4, unread),
            "refused after the start": (self.refusal(started=True), 4, unread),
            "refused with an unknown start": (self.refusal(started=None), 4, unread),
            "refused without a word on the start": (self.refusal(), 4, unread),
            "start as a number": (self.refusal(started=0), 4, unread),
            "ended by a signal": (self.answer(command_status={"kind": "signal", "signal": 9},
                                              evidence="unusable"), 0, ended),
            "lost output": (self.answer(evidence="unusable"), 0, ended),
            "answer for another check": (self.answer(check="lint"), 0, unread),
            "answer of another command": (self.answer(subcommand="record"), 0, unread),
            "success with a failed exit": (self.answer(), 1, unread),
            "refusal with a good exit": (self.refusal(started=False), 0, unread),
            "no receipt": (self.answer(receipt_id=None), 0, unread),
            "no answer": (b"", 0, unread),
            "half an answer": (encoded(self.answer())[:-9], 0, unread),
            "two answers": (encoded(self.answer()) * 2, 0, unread),
            "repeated key": (b'{"ok":true,' + encoded(self.answer())[1:], 0, unread),
            "no text": (b"\xff\n", 0, unread)}
        for name, (output, code, expected) in cases.items():
            with self.subTest(answer=name):
                data = output if isinstance(output, bytes) else encoded(output)
                result = self.judge(data, code, name)

                self.assertEqual((result["record"]["state"], result["action"]), expected)
                if expected[0] == "uncertain":
                    self.assertEqual((result["decision"]["decision"], result["blocker"]),
                                     ("stop", "launch_uncertain"))
                    started = len(self.calls())
                    again = self.judge(encoded(self.answer()), 0, name)
                    self.assertEqual((again["action"], again["blocker"], len(self.calls())),
                                     ("none", "launch_uncertain", started))
                else:
                    self.assertEqual(result["blocker"] is None, expected is applied)
        self.assert_no_child()

    def test_answer_that_cannot_be_read_as_a_whole_proves_nothing(self) -> None:
        for name, text in (("large", "' ' * (2 * 1024 * 1024)"), ("deep", "'[' * 100000")):
            with self.subTest(answer=name):
                write(self.root / "body.py", f"sys.stdout.write({text})\n")
                result = self.run_check(self.check_request(review=known(name)))
                self.assertEqual((result["record"]["state"], result["blocker"]),
                                 ("uncertain", "launch_uncertain"))

    def test_refused_starts_use_no_launch(self) -> None:
        for _ in range(3):
            result = self.judge(encoded(self.refusal(started=False)), 4)
            self.assertEqual((result["blocker"], result["action"]), ("disabled", "not-started"))
        self.assertEqual(self.judge(encoded(self.answer()))["action"], "executed")
        self.assertEqual(len({record["identity"]["attempt_id"] for record in self.operations()}), 4)

    def test_helper_is_called_only_as_decided(self) -> None:
        self.judge(encoded(self.answer()))
        self.assertEqual(self.calls(), [repr(["run", "--task", str(self.task), "--work",
                                              str(self.repo), "--check", "test"])])
        real = recovery_decision.decide
        with mock.patch.object(records, "decide", lambda asked: {
                **real(asked), "decision": "stop", "reason": "launch_limit",
                "next_action": "record_blocker", "submission_allowed": False}):
            stopped = self.judge(encoded(self.answer()), 0, "reviews/2")
            self.assertEqual((stopped["action"], stopped["blocker"]), ("none", "launch_limit"))
            self.assertFalse(self.prepare()["decision"]["submission_allowed"])
        self.assertEqual(len(self.operations()), 1)
        self.assertEqual(len(self.calls()), 1)

    def test_helper_that_cannot_start_uses_no_launch(self) -> None:
        with mock.patch.object(sys, "executable", str(self.root / "absent")):
            result = self.run_check()
        self.assertEqual((result["record"]["state"], result["action"], result["blocker"]),
                         ("verified-unapplied", "not-started", "not-started"))

    def test_helper_above_the_time_limit_is_stopped_and_reaped(self) -> None:
        write(self.root / "body.py", "import signal\nsignal.pause()\n")
        result = self.run_check(limit=0)
        self.assertEqual((result["record"]["state"], result["blocker"]),
                         ("uncertain", "launch_uncertain"))
        self.assert_no_child()

    def test_helper_that_ignores_the_request_to_end_is_stopped(self) -> None:
        write(self.root / "body.py", "import signal\n"
              "signal.signal(signal.SIGTERM, signal.SIG_IGN)\nsignal.pause()\n")
        with mock.patch.object(records, "STOP_SECONDS", 0.1):
            self.run_check(limit=0.5)
        self.assert_no_child()

    def test_probe_that_fails_after_the_check_leaves_its_result(self) -> None:
        self.body(encoded(self.answer()))
        asked: list[str] = []

        def fails_later(component: Json) -> Any:
            asked.append(component["component_id"])
            return self.probe(component) if len(asked) <= 2 else 7

        result = self.run_check(probe=fails_later)

        self.assert_result(result, "rerun", "receipt_missing", "executed")
        self.assertEqual((result["evidence"], result["record"]["state"], result["blocker"]),
                         ("stale", "applied", None))

    def test_nothing_starts_while_the_caller_handles_ended_children(self) -> None:
        self.body(encoded(self.answer()))
        previous = signal.signal(signal.SIGCHLD, signal.SIG_IGN)
        try:
            self.assert_code("children-handled", self.run_check)
        finally:
            signal.signal(signal.SIGCHLD, previous)
        self.assertEqual((self.calls(), self.operations()), ([], []))

    def test_helper_that_the_pin_does_not_name_is_not_used(self) -> None:
        self.body(encoded(self.answer()))
        shutil.copytree(self.root / "fake", self.root / "other")
        other = self.root / "other/scoped-verification.py"
        self.assert_code("helper-not-pinned", lambda: self.run_check(helper=other))
        self.assertEqual((self.calls(), self.operations()), ([], []))


class HelperTests(PrintedCase):
    """Functions of the helper that do not behave as expected."""

    def test_nothing_starts_without_every_function_of_the_helper(self) -> None:
        changed = ("lambda: __import__('types').SimpleNamespace("
                   "**{{**vars(real.load_engine()), {name!r}: {value}}})")
        engines = {"no engine": "None", "empty engine": "object",
                   "failing engine": "lambda: 1 / 0"}
        for name in ("Repository", "check_inputs", "reuse_receipt", "capture_helper"):
            engines[f"{name} is missing"] = changed.format(name=name, value="None")
        for name, value in (("check_inputs", "lambda *_: ({}, {}, set())"),
                            ("reuse_receipt", "lambda *_: (None, None, None)"),
                            ("reuse_receipt", "lambda *_: ({}, None, [])")):
            engines[f"{name} as {value}"] = changed.format(name=name, value=value)
        for name, engine in engines.items():
            with self.subTest(engine=name):
                self.engine = engine
                self.setUp()
                self.body(encoded(self.answer()))
                self.assert_code("helper-unavailable", self.run_check)
                self.assertEqual((self.calls(), self.operations()), ([], []))

    def test_every_accepted_refusal_of_the_helper_comes_before_the_start(self) -> None:
        spec: Any = importlib.util.spec_from_file_location(
            "real_helper", SCRIPTS / "scoped-verification.py")
        helper = importlib.util.module_from_spec(spec)
        with mock.patch.object(sys, "dont_write_bytecode", True):
            spec.loader.exec_module(helper)

        def refused(*further: str, check: str = "test", work: Path = self.repo,
                    task: str = str(self.task), **options: Any) -> str:
            output = io.TextIOWrapper(io.BytesIO())
            with mock.patch.object(sys, "stdout", output):
                helper.main(["run", "--work", str(work), "--task", task, "--check", check,
                             *further], **options)
            answer = json.loads(output.buffer.getvalue())
            self.assertIs(answer["started"], False)
            return answer["error"]

        codes = [refused(version_info=(3, 10)), refused("--unknown"), refused(work=self.root),
                 refused(task="absent"), refused(check="typecheck")]
        with mock.patch.dict(os.environ, ORCHESTRAIL_SCOPED_VERIFICATION="off"):
            codes.append(refused())
        (self.common / "orchestrail-verification").touch()
        codes.append(refused())

        self.assertEqual(self.launches(), [])
        self.assertEqual(sorted(codes), sorted(records.NOT_STARTED))

    def test_nothing_starts_while_the_helper_would_capture_the_output(self) -> None:
        self.body(encoded(self.answer()))
        write(self.root / "home/scripts/capture-output.sh", "exit 1\n")
        for mode in ("", "on"):
            with self.subTest(mode=mode), mock.patch.dict(
                    os.environ, ORCHESTRAIL_OUTPUT_CAPTURE=mode,
                    ORCHESTRAIL_HOME=str(self.root / "home")):
                self.assert_code("capture-mode", self.run_check)
        self.assertEqual((self.calls(), self.operations()), ([], []))

        with mock.patch.dict(os.environ, ORCHESTRAIL_HOME=str(self.root / "home")):
            self.assertEqual(self.run_check()["action"], "executed")


class RuntimeTests(PublishedCase):
    def test_runtime_is_part_of_every_snapshot(self) -> None:
        pin = canonical_digest(self.pin)
        self.run_check(self.check_request(new_risk=True))
        self.prepare()

        saved = self.operations()

        self.assertEqual(len(saved), 3)
        for record in saved:
            self.assertEqual(record["snapshot"]["runtime"], known(pin))
            self.assertEqual(record["pin"], known({"digest": pin, "release": "release-1"}))

    def test_moved_helper_or_changed_profile_prevents_reuse_and_every_start(self) -> None:
        self.prepare()
        saved = self.operations()

        def change_profile() -> None:
            write(self.root / "runtime/profile", "profile 2\n")

        def move_the_helper() -> None:
            write(self.root / "runtime/profile", "profile 1\n")
            copied = self.root / "moved"
            copied.mkdir()
            for name in ("scoped-verification.py", "scoped_verification_engine.py"):
                shutil.copy(SCRIPTS / name, copied / name)
            link = self.root / "runtime/current"
            link.unlink()
            link.symlink_to(copied)

        def exchange_the_helper() -> None:
            write(self.root / "moved/scoped-verification.py",
                  f"open({str(self.root / 'loaded')!r}, 'w').close()\n")

        other = self.worker_request(identity=self.worker_identity(operation_id="dispatch-2"))
        for change in (change_profile, move_the_helper, exchange_the_helper):
            with self.subTest(change=change.__name__):
                change()
                result = self.run_check()
                self.assert_result(result, "stop", "runtime_changed", "none")
                self.assertEqual(result["decision"]["next_action"], "restore_runtime")
                attempt = self.prepare(other)
                self.assertEqual((attempt["decision"]["reason"], attempt["record"]),
                                 ("runtime_changed", None))
                self.assertEqual(self.operations(), saved)
        self.assertFalse((self.root / "loaded").exists(), "a changed helper was loaded")
        self.assertEqual(self.launches(), ["test"])

    def test_unknown_runtime_prevents_reuse_and_every_start(self) -> None:
        saved = self.operations()
        for name, changes in (("no pin", {"pin": None, "loaded": {}}),
                              ("helper not reported", {"loaded": {}}), ("no version", {})):
            with self.subTest(case=name):
                if name == "no version":
                    self.versions["tool"] = unknown()
                self.assert_result(self.run_check(self.check_request(**changes)), "stop",
                                   "runtime_unknown", "none")
                self.assertFalse(self.prepare(self.worker_request(**changes))["decision"][
                    "submission_allowed"])
        self.assertEqual(self.operations(), saved)
        self.assertEqual(self.launches(), ["test"])


class WorkerTests(JournalCase):
    def test_dispatch_is_permitted_once(self) -> None:
        first = self.prepare()
        second = self.prepare()

        self.assertEqual(first.keys(), {"schema_version", "kind", "decision", "record",
                                        "independent_review"})
        self.assertEqual((first["kind"], first["independent_review"]),
                         ("recovery_preparation", "required"))
        self.assertEqual((first["decision"]["decision"], first["decision"]["reason"],
                          first["decision"]["submission_allowed"]),
                         ("rerun", "first_attempt", True))
        self.assertEqual((second["decision"]["reason"], second["decision"]["submission_allowed"]),
                         ("effect_unknown", False))
        self.assertEqual(self.operations(), [first["record"]])

    def test_other_attempt_waits_for_the_outcome_of_the_first(self) -> None:
        first = self.prepare()["record"]
        waiting = self.prepare(self.worker_request("attempt-2"))
        self.assertEqual(waiting["decision"]["reason"], "effect_unknown")
        self.settle(1, "verified-unapplied", self.evidence(), clock=Clock(11))
        self.clock = Clock(12)

        with self.assertRaises(ValueError):
            self.prepare()
        second = self.prepare(self.worker_request("attempt-2"))

        self.assertEqual(second["decision"]["reason"], "retry_authorized")
        self.assertEqual(second["record"]["lineage"],
                         recovery_decision.operation_key(first["identity"]))
        self.settle(1, "applied", self.evidence("12:30:00"), "attempt-2", Clock(13))
        self.clock = Clock(14)
        done = self.prepare(self.worker_request("attempt-3"))
        self.assertEqual((done["decision"]["reason"], done["decision"]["submission_allowed"]),
                         ("effect_applied", False))

    def test_equal_names_in_two_roles_are_two_operations(self) -> None:
        self.prepare()
        other = self.worker_request(identity=self.worker_identity(role="validator"))
        self.assertTrue(self.prepare(other)["decision"]["submission_allowed"])
        self.settle(1, "applied", self.evidence(), clock=Clock(11))
        self.assertEqual({record["identity"]["role"]: record["state"]
                          for record in self.operations()},
                         {"implementer": "applied", "validator": "prepared"})

    def test_number_of_an_attempt_leaves_no_gap(self) -> None:
        def ask(attempt: str) -> Json:
            return self.prepare(self.worker_request(attempt))

        for attempt in ("run.2", "run.0010", "2", "run." + "9" * 5000):
            with self.subTest(attempt=attempt[:9]), self.assertRaises(ValueError):
                ask(attempt)
        self.assertFalse((self.common / STORE).exists())
        first = ask("run.1")["record"]
        self.assertEqual(ask("run.1")["record"], first)
        self.settle(1, "verified-unapplied", self.evidence(), "run.1", Clock(11))
        self.clock = Clock(12)
        before = contents(self.common / STORE)
        with self.assertRaises(ValueError):
            ask("run.3")
        self.assertEqual(contents(self.common / STORE), before)
        self.assertTrue(ask("run.2")["decision"]["submission_allowed"])

    def test_saved_attempt_behind_a_gap_stays_readable(self) -> None:
        first = self.prepare(self.worker_request("run.1"))["record"]
        saved = {**first, "identity": self.worker_identity("run.3")}
        shutil.move(self.folder(first), self.folder(saved))
        (self.folder(saved) / FIRST).write_bytes(encoded(saved))

        self.assertEqual(self.operations(), [saved])
        again = self.prepare(self.worker_request("run.3"))
        self.assertEqual((again["decision"]["reason"], again["record"]), ("effect_unknown", saved))

    def test_wrong_expected_revision_writes_nothing(self) -> None:
        self.prepare()
        self.settle(1, "uncertain", None)
        before = contents(self.common / STORE)
        for revision, state in ((1, "applied"), (3, "applied"), (1, "verified-unapplied")):
            with self.subTest(revision=revision, state=state):
                self.assert_code("revision-conflict", lambda: self.settle(
                    revision, state, self.evidence(), clock=Clock(11)))
                self.assertEqual(contents(self.common / STORE), before)

    def test_equal_repeat_returns_the_saved_revision(self) -> None:
        self.prepare()
        first = self.settle(1, "applied", self.evidence(), clock=Clock(11))
        before = contents(self.common / STORE)
        self.assertEqual(self.settle(1, "applied", self.evidence(), clock=Clock(12)), first)
        self.assertEqual(contents(self.common / STORE), before)

    def test_unfit_evidence_and_missing_operation_change_nothing(self) -> None:
        self.assert_code("operation-missing", lambda: self.settle(1, "uncertain", None))
        self.assertFalse((self.common / STORE).exists())
        self.prepare()
        before = contents(self.common / STORE)
        for changes in ({"authoritative": False}, {"target": "leaf-2"},
                        {"payload_digest": digest("other")},
                        {"observed_at": "2026-01-31T10:00:00Z"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.settle(1, "applied", self.evidence(**changes), clock=Clock(11))
        self.assert_code("operation-missing",
                         lambda: self.settle(1, "uncertain", None, "attempt-2"))
        self.assertEqual(contents(self.common / STORE), before)

    def test_outcome_of_a_check_cannot_be_supplied(self) -> None:
        self.act("kill -9 $$")
        saved = self.run_check()["record"]
        evidence = self.evidence(target="test",
                                 payload_digest=saved["operation"]["payload_digest"])
        with self.assertRaises(ValueError):
            records.settle_operation(self.repo, saved["identity"], saved["revision"],
                                     "verified-unapplied", evidence, clock=Clock(11),
                                     lock_seconds=0)
        self.assertEqual(self.operations(), [saved])

    def test_grant_of_an_earlier_attempt_is_used(self) -> None:
        research = self.research("leaf-1")
        grant = research["grant"]
        first = self.prepare(self.worker_request(**research))
        self.assertEqual(first["record"]["grant"], {
            name: grant[name] for name in ("grant_id", "expires_at", "authority")})

        second = self.prepare(self.worker_request(
            identity=self.worker_identity(operation_id="dispatch-2"), **research))

        self.assertEqual((second["decision"]["reason"], second["record"]), ("grant_used", None))


class JournalTests(JournalCase):
    def test_no_journal_is_an_empty_list_and_reading_creates_nothing(self) -> None:
        self.assertEqual(self.operations(), [])
        self.assertFalse((self.common / STORE).exists())

    def test_everything_in_the_journal_is_private_and_valid(self) -> None:
        self.prepare()
        self.settle(1, "uncertain", None)
        self.settle(2, "applied", self.evidence(), clock=Clock(11))
        self.clock = Clock(12)
        previous = os.umask(0)
        try:
            self.run_check()
            self.run_check(self.check_request(check="lint"))
        finally:
            os.umask(previous)

        revisions = 0
        for path in [self.common / STORE, *(self.common / STORE).rglob("*")]:
            with self.subTest(path=path.name):
                self.assertEqual(path.stat().st_mode & 0o777, 0o700 if path.is_dir() else 0o600)
                if path.name.startswith("0000") and path.suffix == ".json":
                    record = json.loads(path.read_bytes())
                    recovery_decision.validate_record(record)
                    self.assertEqual(path.read_bytes(), encoded(record))
                    self.assertEqual(path.name, f"{record['revision']:08}.json")
                    self.assertEqual(path.parent, self.folder(record))
                    revisions += 1
        self.assertEqual(revisions, 7)

    def test_list_has_the_latest_revisions_in_the_order_of_preparation(self) -> None:
        names = [f"dispatch-{number}" for number in range(6)]
        for name in names:
            self.prepare(self.worker_request(identity=self.worker_identity(operation_id=name)))
        records.settle_operation(self.repo, self.worker_identity(operation_id=names[2]), 1,
                                 "uncertain", None, clock=self.clock, lock_seconds=0)
        listed = os.listdir

        found = self.operations()
        with mock.patch.object(os, "listdir", lambda *path: listed(*path)[::-1]):
            self.assertEqual(self.operations(), found)

        self.assertEqual([record["identity"]["operation_id"] for record in found], names)
        self.assertEqual([record["revision"] for record in found], [1, 1, 2, 1, 1, 1])

    def damages(self) -> dict[str, tuple[str, Callable[[Path], object]]]:
        """Return changes of the first revision of an operation with the expected reason."""
        def replace(**changes: Any) -> Callable[[Path], None]:
            return lambda path: write_record({**json.loads(path.read_bytes()), **changes}, path)

        def write_record(record: Json, path: Path) -> None:
            path.write_bytes(encoded(record))

        def link(path: Path) -> None:
            shutil.move(path, self.root / "elsewhere")
            path.symlink_to(self.root / "elsewhere")

        def pipe(path: Path) -> None:
            path.unlink()
            os.mkfifo(path, 0o600)

        def directory(path: Path) -> None:
            path.unlink()
            path.mkdir(0o700)

        def lose_the_intent(path: Path) -> None:
            path.with_name("answer.json").touch(0o600)
            path.with_name("answer.json").write_bytes(b"{}")
            path.unlink()

        def lock(path: Path) -> Path:
            return path.parent.parent / "lock"

        return {
            "file for others": ("not-private", lambda path: path.chmod(0o644)),
            "directory for others": ("not-private", lambda path: path.parent.chmod(0o755)),
            "linked file": ("not-private", link),
            "linked directory": ("not-private", lambda path: link(path.parent)),
            "second name": ("not-private", lambda path: os.link(path, self.root / "second")),
            "pipe": ("not-private", pipe),
            "directory as revision": ("not-private", directory),
            "foreign file of the operation": (
                "foreign-entry", lambda path: path.with_name("note.txt").touch(0o600)),
            "foreign file of the task": (
                "foreign-entry", lambda path: lock(path).with_name("note.txt").touch(0o600)),
            "bytes in a lock": ("foreign-entry", lambda path: lock(path).write_bytes(b"x")),
            "unknown version": ("unsupported-version", replace(schema_version=2)),
            "other state": ("invalid-record", replace(state="uncertain")),
            "other identity": ("invalid-record",
                               replace(identity=self.worker_identity(role="reviewer"))),
            "other form": ("invalid-record",
                           lambda path: path.write_bytes(path.read_bytes() + b"\n")),
            "half a file": ("unreadable", lambda path: path.write_bytes(path.read_bytes()[:-9])),
            "empty file": ("unreadable", lambda path: path.write_bytes(b"")),
            "deep file": ("unreadable", lambda path: path.write_bytes(b"[" * 100_000)),
            "large file": ("too-large", lambda path: path.write_bytes(b" " * (1024 * 1024 + 1))),
            "answer without an intent": ("revision-missing", lose_the_intent),
            "missing revision": ("invalid-record",
                                 lambda path: path.rename(path.with_name("00000002.json")))}

    def test_unacceptable_entry_is_reported_and_nothing_starts(self) -> None:
        for name, (reason, damage) in self.damages().items():
            with self.subTest(damage=name):
                self.begin()
                kept = self.prepare(self.worker_request(
                    identity=self.worker_identity(operation_id="kept")))["record"]
                damaged = self.prepare()["record"]
                damage(self.folder(damaged) / FIRST)
                before = contents(self.common / STORE)

                refused = self.assert_code("store-damaged", self.operations)
                self.assertEqual([problem["reason"] for problem in refused.problems], [reason])
                self.assertIn(kept, refused.operations)
                for call in (self.run_check, self.prepare,
                             lambda: self.settle(1, "uncertain", None)):
                    with self.assertRaises(records.JournalRefused):
                        call()
                self.assertEqual({path: value for path, value in contents(
                    self.common / STORE).items() if "review-" not in path}, before)
        self.assertEqual(self.launches(), [])

    def test_step_that_is_not_possible_between_two_revisions_is_refused(self) -> None:
        first = self.prepare()["record"]
        self.settle(1, "uncertain", None)
        (self.folder(first) / "00000002.json").write_bytes(encoded({**first, "revision": 2}))
        refused = self.assert_code("store-damaged", self.operations)
        self.assertEqual([problem["reason"] for problem in refused.problems], ["invalid-record"])

    def test_unsafe_store_is_refused(self) -> None:
        self.prepare()
        calls = (self.operations, self.run_check, self.prepare)
        for directory in (self.common / STORE, self.store()):
            with self.subTest(directory=directory.name, unsafe="mode"):
                directory.chmod(0o750)
                for call in calls:
                    self.assert_code("store-unsafe", call)
                directory.chmod(0o700)
            with self.subTest(directory=directory.name, unsafe="link"):
                aside = self.root / "aside"
                directory.rename(aside)
                directory.symlink_to(aside)
                for call in calls:
                    self.assert_code("store-unsafe", call)
                directory.unlink()
                aside.rename(directory)
        (self.common / STORE / "note.txt").touch()
        for call in calls:
            self.assert_code("store-damaged", call)
        self.assertEqual(self.launches(), [])

    def test_damage_in_another_task_does_not_matter(self) -> None:
        self.prepare(self.worker_request(identity=self.worker_identity(task_id="task-2")))
        next(self.store("task-2").glob("*/" + FIRST)).write_bytes(b"{")

        self.assertTrue(self.prepare()["decision"]["submission_allowed"])
        self.assertEqual(len(self.operations()), 1)
        self.assert_code("store-damaged", lambda: self.operations(task_id="task-2"))

    def test_names_that_join_to_the_same_text_stay_apart(self) -> None:
        pairs = (("a", "b/c"), ("a/b", "c"))
        for project, task in pairs:
            self.prepare(self.worker_request(
                identity=self.worker_identity(project_id=project, task_id=task)))
        for project, task in pairs:
            found = records.list_operations(self.repo, project_id=project, task_id=task)
            self.assertEqual([record["identity"]["project_id"] for record in found], [project])

    def test_worktrees_share_the_journal_without_changing_the_inputs(self) -> None:
        second = self.root / "second"
        git("worktree", "add", "--quiet", "--detach", str(second), cwd=self.repo)
        first = self.run_check()["record"]
        again = self.run_check(self.check_request(review=known("reviews/2")))["record"]
        self.assertEqual(first["snapshot"], again["snapshot"])

        records.prepare_operation(second, self.worker_request(), probe=self.probe,
                                  clock=self.clock, lock_seconds=0)
        self.assertEqual(len(self.operations()), 3)
        self.assertEqual(self.operations(second), self.operations())
        self.assertEqual(self.operations(second, "task-2"), [])
        self.assertEqual(git("status", "--porcelain", cwd=self.repo), "")

    def test_result_shares_no_part_with_the_request(self) -> None:
        for call, request in ((self.run_check, self.check_request()),
                              (self.prepare, self.worker_request())):
            with self.subTest(call=call.__name__):
                before = copy.deepcopy(request)
                result = call(request)
                self.assertEqual(request, before)
                self.assertFalse(parts(result) & parts(request))

    def test_directory_outside_of_a_repository_is_refused(self) -> None:
        self.assert_code("not-a-repository", lambda: self.operations(self.root / "runtime"))


class WriterTests(JournalCase):
    def test_revision_that_another_writer_saved_is_kept(self) -> None:
        saved = self.prepare()["record"]
        other = recovery_decision.transition(saved, 1, "verified-unapplied", self.evidence(),
                                             "2026-01-31T10:45:00Z")

        def save_first() -> None:
            path = self.folder(saved) / "00000002.json"
            path.touch(0o600)
            path.write_bytes(encoded(other))

        clock = Clock(11)
        clock.actions[1] = save_first
        refused = self.assert_code("revision-conflict", lambda: self.settle(
            1, "applied", self.evidence(), clock=clock))
        self.assertEqual(self.operations(), [other])
        self.assertIsNone(refused.quarantined)
        self.assertFalse((self.store() / "quarantine").exists())

    def test_bytes_that_lose_at_the_last_moment_go_to_quarantine(self) -> None:
        first = self.prepare()["record"]
        shutil.rmtree(self.common / STORE)
        planted = encoded({**first, "reason": "saved by another writer"})
        install = atomic_filesystem.install_publication_file

        def raced(source: int, directory: int, name: str) -> None:
            if name == FIRST:
                descriptor = os.open(name, os.O_WRONLY | os.O_CREAT, 0o600, dir_fd=directory)
                os.write(descriptor, planted)
                os.close(descriptor)
            install(source, directory, name)

        with mock.patch.object(atomic_filesystem, "install_publication_file", raced):
            refused = self.assert_code("revision-conflict", self.prepare)

        self.assertEqual((self.folder(first) / FIRST).read_bytes(), planted)
        kept = Path(refused.quarantined)
        self.assertEqual(kept.parent, self.store() / "quarantine")
        self.assertEqual(kept.stem, hashlib.sha256(kept.read_bytes()).hexdigest())
        self.assertEqual(json.loads(kept.read_bytes())["identity"], first["identity"])
        self.assertEqual(kept.stat().st_mode & 0o777, 0o600)
        self.assertEqual([record["reason"] for record in self.operations()],
                         ["saved by another writer"])

    def test_lock_that_stays_busy_refuses_and_starts_nothing(self) -> None:
        self.prepare()
        with contextlib.closing(open(self.store() / "lock", "r+b")) as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            self.assert_code("busy", self.prepare)
            self.assert_code("busy", lambda: self.settle(1, "uncertain", None))
            self.assert_code("busy", self.run_check)
        self.assertEqual(self.launches(), [])
        self.assertEqual([record["revision"] for record in self.operations()], [1])

    def test_running_check_excludes_another_one_of_its_review(self) -> None:
        for name in ("started", "gate"):
            os.mkfifo(self.root / name)
        self.act("echo > ../started; read line < ../gate")
        process = self.separate(self.run_check)
        try:
            (self.root / "started").read_text(encoding="utf-8")
            later = Clock(12)
            for check in ("test", "lint"):
                self.assert_code("busy", lambda: self.run_check(self.check_request(check=check),
                                                                clock=later))
            self.assertTrue(self.prepare(clock=later)["decision"]["submission_allowed"])
        finally:
            write(self.root / "gate", "go\n")
            code = self.exit_code(process)
        self.assertEqual(code, 0)
        self.assertEqual(self.launches(), ["test"])

    def test_only_one_of_several_writers_may_dispatch(self) -> None:
        def dispatch(number: int) -> Callable[[], object]:
            return lambda: self.prepare(clock=Clock(10 + number), lock_seconds=60)["decision"][
                "submission_allowed"]

        processes = [self.separate(dispatch(number)) for number in range(4)]
        codes = [self.exit_code(process) for process in processes]
        self.assertEqual(codes.count(0), 1)
        self.assertEqual(len(self.operations()), 1)

    def test_clock_that_is_not_after_the_last_step_is_refused(self) -> None:
        self.prepare()
        saved = self.operations()
        for call in (self.prepare, self.run_check):
            with self.subTest(call=call.__name__):
                self.clock = Clock(9)
                self.assert_code("clock-behind", call)
        self.assertEqual(self.launches(), [])
        self.assertEqual(self.operations(), saved)


    def test_clock_that_stands_still_or_goes_back_is_refused_for_every_step(self) -> None:
        self.prepare()
        saved = self.operations()
        other = self.worker_request(identity=self.worker_identity(operation_id="dispatch-2"))
        for name, now in (("equal", saved[0]["updated_at"]), ("earlier", "2026-01-31T09:00:00Z")):
            def clock(now: str = now) -> str:
                return now

            with self.subTest(clock=name):
                self.assert_code("clock-behind", lambda: self.prepare(other, clock=clock))
                self.assert_code("clock-behind",
                                 lambda: self.settle(1, "uncertain", None, clock=clock))
                self.assert_code("clock-behind", lambda: self.settle(
                    1, "applied", self.evidence(), clock=clock))
                self.assertEqual(self.operations(), saved)
        settled = self.settle(1, "uncertain", None)
        self.assertEqual(self.settle(1, "uncertain", None, clock=Clock(9)), settled)

    def test_clock_that_goes_back_during_a_check_leaves_it_to_the_next_call(self) -> None:
        times = iter(("2026-01-31T11:00:00Z", "2026-01-31T10:00:00Z"))
        self.assert_code("clock-behind", lambda: self.run_check(clock=lambda: next(times)))
        self.assertEqual([record["state"] for record in self.operations()], ["prepared"])
        self.clock = Clock(12)
        self.assertEqual(self.run_check()["action"], "executed")
        self.assertEqual([record["state"] for record in self.operations()], ["applied"] * 2)


class ArgumentTests(JournalCase):
    def malformed(self) -> dict[str, Any]:
        return {"nested": nested(100_000), "unprintable": Unprintable(), "generator": iter(()),
                "bytes": b"text", "number key": {1: "a", "b": 2}, "number": 7}

    def assert_refused(self, call: Callable[[], object]) -> None:
        with self.assertRaises(ValueError):
            call()
        self.assertFalse((self.common / STORE).exists())

    def each(self, request: Json) -> Iterator[tuple[str, Any]]:
        yield "further field", {**request, "further": None}
        for name in request:
            yield f"without {name}", {key: value for key, value in request.items() if key != name}
        for kind, value in self.malformed().items():
            yield f"request as {kind}", value
            for name in request:
                yield f"{name} as {kind}", {**request, name: value}

    def test_malformed_request_is_refused_before_the_journal_exists(self) -> None:
        for call, request in ((self.run_check, self.check_request()),
                              (self.prepare, self.worker_request())):
            for name, broken in self.each(request):
                with self.subTest(call=call.__name__, case=name):
                    self.assert_refused(lambda: call(broken))

    def test_wrong_value_of_a_check_is_refused(self) -> None:
        identity = self.check_request()["identity"]
        for changes in ({"check": "build"}, {"check": ["test"]}, {"review": unknown()},
                        {"tools": ["a", "a"]}, {"policy": [""]}, {"dependencies": ["a\nb"]},
                        {"identity": {**identity, "attempt_id": "1"}},
                        {"identity": {**identity, "role": ""}}, {"new_risk": 1},
                        {"loaded": {"tool": known("relative")}}, {"task": ""}):
            with self.subTest(changes=changes):
                self.assert_refused(lambda: self.run_check(self.check_request(**changes)))

    def test_malformed_settlement_is_refused_with_and_without_a_journal(self) -> None:
        identity, evidence = self.worker_identity(), self.evidence()
        cases: dict[str, tuple[Any, Any, Any]] = {
            "unknown state": (identity, "other", evidence),
            "no step": (identity, "prepared", evidence),
            "no evidence": (identity, "applied", None),
            "evidence too early": (identity, "uncertain", evidence),
            "no text": (identity, "applied", {**evidence, "source": "\ud800"})}
        for name, value in {**self.malformed(), "set": {1, 2}, "object": object(),
                            "not a number": float("nan")}.items():
            cases[f"evidence as {name}"] = (identity, "applied", value)
            cases[f"state as {name}"] = (identity, value, None)
            cases[f"identity as {name}"] = (value, "uncertain", None)
            cases[f"role as {name}"] = ({**identity, "role": value}, "uncertain", None)
            for part in evidence:
                cases[f"{part} as {name}"] = (identity, "applied", {**evidence, part: value})
        for has_journal in (False, True):
            if has_journal:
                self.prepare()
            before = contents(self.common / STORE)
            for name, (named, state, proof) in cases.items():
                with self.subTest(case=name, journal=has_journal), self.assertRaises(ValueError):
                    records.settle_operation(self.repo, named, 1, state, proof, clock=Clock(11),
                                             lock_seconds=0)
            self.assertEqual(contents(self.common / STORE), before)

    def test_path_that_is_no_usable_text_is_refused(self) -> None:
        class Location:
            def __init__(self, value: Any) -> None:
                self.value = value

            def __fspath__(self) -> Any:
                return self.value

        for name, value in {"bytes": Location(os.fsencode(self.helper)), "number": Location(7),
                            "empty": "", "null byte": "/a\0b", "no text": "/\ud800"}.items():
            with self.subTest(path=name):
                self.assert_refused(lambda: self.run_check(helper=value))
                self.assert_refused(lambda: records.run_check(value, self.check_request()))
                self.assert_refused(lambda: records.prepare_operation(value, self.worker_request()))
                self.assert_refused(lambda: records.settle_operation(
                    value, self.worker_identity(), 1, "uncertain", None))
                self.assert_refused(lambda: records.list_operations(
                    value, project_id=PROJECT, task_id=TASK))

    def test_only_a_worker_is_prepared(self) -> None:
        operation = self.worker_request()["operation"]
        for kind in ("check", "provider", "deploy"):
            with self.subTest(kind=kind):
                self.assert_refused(lambda: self.prepare(self.worker_request(operation={
                    **operation, "type": kind, "external_reference": known("reference")})))
        supplied = {**self.worker_request()["snapshot"], "runtime": known(digest("pin"))}
        self.assert_refused(lambda: self.prepare(self.worker_request(snapshot=supplied)))

    def test_wrong_option_is_refused(self) -> None:
        for options in ({"limit": -1}, {"limit": None}, {"limit": float("nan")}, {"limit": True},
                        {"lock_seconds": -1}, {"lock_seconds": "1"}, {"probe": None},
                        {"clock": None}, {"helper": "scoped-verification.py"}, {"helper": None}):
            with self.subTest(options=options):
                self.assert_refused(lambda: self.run_check(**options))
        for work, project, task in ((self.repo, None, TASK), (self.repo, PROJECT, ""),
                                    (self.repo, PROJECT, Unprintable()), (None, PROJECT, TASK),
                                    (7, PROJECT, TASK), (Unprintable(), PROJECT, TASK)):
            with self.assertRaises(ValueError):
                records.list_operations(work, project_id=project, task_id=task)


if __name__ == "__main__":
    unittest.main()
