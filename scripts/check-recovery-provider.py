#!/usr/bin/env python3
"""Offline checks for provider requests that are guarded against a second effect after an interruption."""
from __future__ import annotations

import ast
from collections.abc import Callable, Iterator
import contextlib
import copy
from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone
import functools
import hashlib
import importlib.util
import io
import itertools
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from types import ModuleType, SimpleNamespace
from typing import Any
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
# Background work of a user's Git configuration must not touch the disposable repositories.
os.environ["GIT_CONFIG_GLOBAL"] = os.devnull

import delivery_controller  # noqa: E402
from delivery_controller import Checkpoints  # noqa: E402
from delivery_git import Pull  # noqa: E402
import delivery_state  # noqa: E402
from delivery_state import Blocked, Lease, Recovery, RecoveryLease, bind, record_digest  # noqa: E402
import recovery_decision  # noqa: E402
from recovery_provider_fixture import FAULTS, FakeReceiver, NoReply, Refused, Stopped  # noqa: E402
import recovery_runtime  # noqa: E402

Json = dict[str, Any]


def load_script(name: str) -> ModuleType:
    """Load a script whose file name is no module name."""
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), SCRIPTS / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


INTEGRATION = load_script("check-delivery-integration")
SESSION = load_script("delivery-session")

PROJECT = "sample-project"
TASK = "sample-task"
REPOSITORY = "example/delivery"
POLICY = 3
START = datetime(2026, 1, 31, 10, 30, tzinfo=timezone.utc)
OID = "a" * 40
TREE = "b" * 40
TIP = "c" * 40
IDENTITY_FIELDS = ("stage", "action", "repository", "number", "branch", "head", "target")
OPEN = ("prepared", "uncertain")
MERGING = ("integration", "closure")
MISSING: Any = object()
VERSIONS = {"tool": "tool 1.0", "harness": "harness 1.0"}


# Values

def known(value: Any) -> Json:
    return {"value": value, "reason": None}


def unknown(reason: str = "not measured") -> Json:
    return {"value": None, "reason": reason}


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def canonical_digest(value: Any) -> str:
    return digest(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")))


def stamp(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def nested(depth: int) -> list[Any]:
    """Return empty lists inside each other, which neither a copy nor a printout can follow."""
    value: list[Any] = []
    for _ in range(depth):
        value = [value]
    return value


class Unprintable:
    """A value that fails the test as soon as a message contains it."""

    def __repr__(self) -> str:
        raise AssertionError("an unchecked value was formatted")


def malformed() -> dict[str, Any]:
    """Return values that no field of a recovery part or an intent allows."""
    return {"nested": nested(100_000), "unprintable": Unprintable(), "generator": iter(()),
            "bytes": b"text", "number key": {1: "a", "b": 2}, "empty": "", "two lines": "a\nb",
            "text that no file can hold": "\ud800"}


def places(value: Any, path: tuple[Any, ...] = ()) -> Iterator[tuple[Any, ...]]:
    """Yield the path of every value inside a JSON document, the document itself included."""
    yield path
    items = value.items() if isinstance(value, dict) else (
        enumerate(value) if isinstance(value, list) else ())
    for name, inner in items:
        yield from places(inner, (*path, name))


def replaced(document: Any, path: tuple[Any, ...], value: Any) -> Any:
    """Return a copy of the document with another value at one path."""
    if not path:
        return value
    result = copy.deepcopy(document)
    target = result
    for name in path[:-1]:
        target = target[name]
    target[path[-1]] = value
    return result


def intent_of(action: str = "merge", **changes: Any) -> Json:
    """Return a publication intent as the controller records it, for any of the four actions."""
    number = None if action in ("push", "create") else 7
    target = "feature/x" if action == "push" else "main"
    return {"stage": "integration", "action": action, "repository": REPOSITORY, "number": number,
            "branch": "feature/x", "head": OID, "original_base": "main", "target": target,
            "target_tip": TIP, "tree": TREE, **changes}


def expected_identity(intent: Json) -> Json:
    """Form the provider identity as recorded, without the controller."""
    where = f"#{intent['number']}" if intent["number"] is not None else f"@{intent['branch']}"
    target = f"{intent['repository']}{where}:{intent['target']}"
    return {"operation_id": canonical_digest({name: intent[name] for name in IDENTITY_FIELDS}),
            "target": target, "external_reference": f"{intent['action']}:{target}:{intent['head']}"}


def payload_digest(intent: Json) -> str:
    """Return the key under which the delivery record holds the pending effect of an intent."""
    return digest(json.dumps(intent, sort_keys=True, separators=(",", ":")))


# Interruptions and time

class Crash(BaseException):
    """The process ends here. No handler of the controller may survive it."""


class Clock:
    """A wall clock that moves a little with every look, and further when the test says so."""

    def __init__(self) -> None:
        self.now = START.timestamp()

    def __call__(self) -> float:
        self.now += 0.001
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class Writes:
    """Counts the writes of one delivery record and ends the process around one of them."""

    def __init__(self, path: Path, crash: tuple[int, str]) -> None:
        self.path = path
        self.crash = crash
        self.count = 0
        self.original = delivery_state.replace_durably

    def __call__(self, path: Path, *arguments: Any, **options: Any) -> None:
        if path != self.path:
            self.original(path, *arguments, **options)
            return
        self.count += 1
        if self.crash == (self.count, "before"):
            raise Crash
        self.original(path, *arguments, **options)
        if self.crash == (self.count, "after"):
            raise Crash


# Disposable deliveries

GIT_BYTES = delivery_state.git_bytes
FACTS: dict[tuple[str, ...], bytes] = {}
FULL_OID = re.compile(r"[0-9a-f]{40}(?:\^\{tree\})?")


def remembered_git(root: Path, *arguments: str, **options: Any) -> bytes:
    """Read what full object IDs or the format of a repository determine only once, and all else again."""
    names = [argument for argument in arguments[1:] if not argument.startswith("-") and argument != "1"]
    constant = arguments == ("rev-parse", "--show-object-format") or arguments[0] == "check-ref-format"
    fixed = not options and (constant or arguments[0] in ("ls-tree", "merge-base", "rev-list", "rev-parse")
                             and names and all(FULL_OID.fullmatch(name) for name in names))
    if not fixed:
        return GIT_BYTES(root, *arguments, **options)
    key = (str(root), *arguments)
    if key not in FACTS:
        FACTS[key] = GIT_BYTES(root, *arguments)
    return FACTS[key]


# Three full object IDs decide this check as well.
remembered_numbers = functools.cache(delivery_controller.refuse_collisions)


class World:
    """One delivery at a chosen stage. Every test starts from the same record and base."""

    def __init__(self, fixture: Any, delivery: Any, pull: Pull | None) -> None:
        self.fixture = fixture
        self.delivery = delivery
        self.binding = delivery.binding
        self.pull = pull
        self.path: Path = fixture.record_file(delivery)
        self.saved = self.path.read_bytes()
        self.start = self.tip = fixture.live()

    def reset(self) -> None:
        self.path.write_bytes(self.saved)
        self.publish(self.start)

    def publish(self, tip: str) -> None:
        if tip != self.tip:
            self.tip = self.fixture.publish(tip)

    def advance(self) -> None:
        """Let somebody else change another path of the base."""
        self.tip = self.fixture.advance({"elsewhere.txt": f"{self.tip}\n"})

    def land(self) -> Pull:
        """Merge the pull request on the present base and return what the provider then reports."""
        merged = self.fixture.land(self.pull)
        self.tip = self.fixture.live()
        return merged

    def record(self) -> Json:
        return json.loads(self.path.read_bytes())

    def write(self, record: Json) -> None:
        self.path.write_text(json.dumps(record), encoding="utf-8")

    def policy(self) -> Json:
        return self.fixture.policy(self.delivery, self.tip)


FIXTURES: list[Any] = []


def new_fixture() -> Any:
    fixture = INTEGRATION.IntegrationFixture()
    FIXTURES.append(fixture)
    fixture.setUp()
    return fixture


def tearDownModule() -> None:
    for fixture in FIXTURES:
        fixture.doCleanups()


def plan_merge(fixture: Any, delivery: Any) -> None:
    with Lease(delivery.binding) as lease:
        controller = Checkpoints(delivery.binding, lease)
        merge = controller.next_merge(fixture.live())
        controller.begin_merge(merge, merge.tree)


@functools.cache
def merge_world() -> World:
    """One pull request on the target branch with a planned merge."""
    fixture = new_fixture()
    delivery = fixture.ready(fixture.main, INTEGRATION.LOCKS.SPEC, {"first.txt": "first\n"}, numbers=[1])
    plan_merge(fixture, delivery)
    return World(fixture, delivery, delivery.pulls[0])


@functools.cache
def stack_world() -> World:
    """The second pull request of a stack, which has to be retargeted before its merge."""
    fixture = new_fixture()
    delivery = fixture.ready(fixture.main, INTEGRATION.LOCKS.SPEC, {"first.txt": "first\n"},
                             {"next.txt": "next\n"}, numbers=[1, 2])
    fixture.integrated(delivery)
    plan_merge(fixture, delivery)
    return World(fixture, delivery, delivery.pulls[1])


@functools.cache
def pair_world() -> World:
    """Two pull requests of a stack, of which the first has a planned merge."""
    fixture = new_fixture()
    delivery = fixture.ready(fixture.main, INTEGRATION.LOCKS.SPEC, {"first.txt": "first\n"},
                             {"next.txt": "next\n"}, numbers=[1, 2])
    plan_merge(fixture, delivery)
    return World(fixture, delivery, delivery.pulls[0])


@functools.cache
def closure_world() -> World:
    """A planned closure pull request, whose merge completes the delivery."""
    fixture = new_fixture()
    main, spec, branch = fixture.main, INTEGRATION.LOCKS.SPEC, "docs/closure"
    delivery = fixture.ready(main, spec, {"first.txt": "first\n"}, numbers=[1])
    fixture.integrated(delivery)
    live, text = fixture.live(), (main / spec).read_text(encoding="utf-8")
    blob = fixture.git(main, "hash-object", "-w", str(main / spec))
    with Lease(delivery.binding) as lease:
        controller = Checkpoints(delivery.binding, lease)
        lease.begin("finalization", {"operation": "finalization"})
        lease.accept("finalization", {"status": "finalized", "resolution": {"task_path": "archived"}})
        lease.begin("closure", {"tip": live, "delta": [
            {"path": "closed.txt", "before": None, "after": ["100644", blob]}]})
        controller.reserve_closure_branch(branch, live)
        head = fixture.commit({"closed.txt": text}, [live], live)
        fixture.git(main, "update-ref", f"refs/heads/{branch}", head)
        controller.accept_closure_commit(branch, head)
        pull = Pull(REPOSITORY, 2, "dev", branch, head, "open", False)
        controller.plan_closure(pull, live)
    return World(fixture, delivery, pull)


@functools.cache
def draft_world() -> World:
    """A delivery that still writes its specification and has no pull request."""
    fixture = new_fixture()
    binding = bind(fixture.main, INTEGRATION.LOCKS.SPEC, "dev", INTEGRATION.LOCKS.ORIGIN, fixture.live(),
                   repository_id=12)
    with Lease(binding) as lease:
        Checkpoints(binding, lease).begin_draft()
    return World(fixture, INTEGRATION.Delivery(binding, []), None)


class GuardCase(unittest.TestCase):
    """A controller on a real delivery record, with a receiver, a clock and a small runtime of its own."""

    @staticmethod
    def make_world() -> World:
        return merge_world()

    def setUp(self) -> None:
        self.enterContext(mock.patch.object(delivery_state, "git_bytes", remembered_git))
        self.enterContext(mock.patch.object(delivery_controller, "refuse_collisions", remembered_numbers))
        self.probe_answers: dict[str, Json] = {name: known(text) for name, text in VERSIONS.items()}
        self.enterContext(mock.patch.object(
            recovery_runtime, "probe_version", lambda component: self.probe_answers[component["component_id"]]))
        self.world = self.make_world()
        self.world.reset()
        self.clock = Clock()
        self.receiver = FakeReceiver(self.clock)
        self.numbers = itertools.count(1)
        self.runtime = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for name in ("rules", "profile", "tool", "harness"):
            (self.runtime / name).write_text(name, encoding="utf-8")
        self.pin = self.new_pin()

    # The runtime

    def new_pin(self, *helpers: Path, release: str = "release-1") -> Json:
        """Pin the program that really runs here, unless the test names other helpers."""
        rows = [{"component_id": f"helper-{index}", "kind": "helper", "location": str(path)}
                for index, path in enumerate(helpers or (SCRIPTS / "delivery_controller.py",))]
        rows += [{"component_id": name, "kind": name, "location": str(self.runtime / name)}
                 for name in ("rules", "profile", "tool", "harness")]
        return recovery_runtime.create_pin(rows, release=release, now="2026-01-31T09:00:00Z",
                                           probe=lambda component: known(VERSIONS[component["component_id"]]))

    def change_runtime(self) -> None:
        (self.runtime / "profile").write_text("another profile", encoding="utf-8")

    def restore_runtime(self) -> None:
        (self.runtime / "profile").write_text("profile", encoding="utf-8")

    # The recovery part

    def target(self) -> str:
        pull = self.world.pull
        return f"{REPOSITORY}#{7 if pull is None else pull.number}:dev"

    def grant(self, operation: str = "submit", **changes: Any) -> Json:
        return {"schema_version": 1, "kind": "recovery_grant", "grant_id": f"{operation}-{next(self.numbers)}",
                "operation": operation, "project_id": PROJECT, "target": self.target(),
                "policy_generation": POLICY, "issued_at": stamp(START - timedelta(hours=1)),
                "expires_at": stamp(START + timedelta(hours=1)), "revoked": False,
                "authority": {"reference": "approvals/1", "digest": digest("approval")}, **changes}

    def part(self, operation: str = "submit", **changes: Any) -> Json:
        """Return a part that permits its operation, before the changes of a test."""
        names = ("inputs", "dependencies", "requirements", "policy", "command", "environment")
        fields = {
            "schema_version": 1, "kind": "recovery_part", "project_id": PROJECT, "task_id": TASK,
            "policy_generation": known(POLICY), "pin": self.pin, "purpose": "ordinary",
            "remaining_reservation": known("10.5"),
            "snapshot": {**{name: known(digest(name)) for name in names},
                         "runtime": unknown("measured by the controller")},
            "artifact": known({"reference": "artifacts/1", "digest": digest("artifact")}),
            "obligations": [{"obligation_id": "keep-evidence", "role": "implementer"},
                            {"obligation_id": "review-change", "role": "reviewer"}],
            "repair_budget": known({"local": {"used": 1, "limit": 2}, "escalated": {"used": 0, "limit": 0}}),
            "review": known("reviews/1"),
            "cost_reference": known({"reference": "costs/1", "amount": "0.25", "unit": "USD",
                                     "basis": "reserved"}),
            "measurements": {"coverage": known("complete"), "duration": known(12),
                             "expense_references": ["expenses/1"]}}
        if "grant" not in changes:
            fields["grant"] = self.grant(operation)
        return {**copy.deepcopy(fields), **changes}

    # Sessions

    @contextlib.contextmanager
    def session(self, *, recovering: bool = False) -> Iterator[Any]:
        """Open the record as a new process does, without anything from an earlier session."""
        binding = self.world.binding
        lease = RecoveryLease(Recovery(binding, None, True)) if recovering else Lease(binding)
        with lease:
            controller = Checkpoints(binding, lease)
            controller.wall_clock = self.clock
            if not recovering:
                self.hold_lock(controller)
            yield controller

    def hold_lock(self, controller: Any) -> None:
        """Own merges into the base again, because every settled effect gives the lock back."""
        if controller.lease.read()["stage"] in MERGING:
            self.assertEqual(controller.acquire_integration(), {"acquired": True})

    @staticmethod
    def options(recovery: Any) -> Json:
        return {} if recovery is MISSING else {"recovery": recovery}

    def begin(self, controller: Any, recovery: Any = MISSING, *, pull: Pull | None = None) -> Json:
        return controller.begin_publication(pull or self.world.pull, self.world.tip, self.world.policy(),
                                            **self.options(recovery))

    def confirm(self, controller: Any, intent: Json, recovery: Any = MISSING, *, retry_after: int = 0) -> Any:
        answer = controller.confirm_unapplied(intent, self.world.pull, self.world.tip, "transient-no-effect",
                                              retry_after=retry_after, **self.options(recovery))
        self.hold_lock(controller)
        return answer

    def read_back(self, controller: Any, observed: Pull, recovery: Any = MISSING) -> Any:
        answer = controller.reconcile_publication(observed, self.world.tip, **self.options(recovery))
        self.hold_lock(controller)
        return answer

    def request(self, fault: str | None = None) -> Json:
        """Send one guarded request in a session of its own and return what the session handed out."""
        with self.session() as controller:
            answer = self.begin(controller, self.part())
        if fault is not None:
            self.receiver.fail_next(fault)
        with contextlib.suppress(Refused, NoReply, Stopped):
            self.receiver.submit(answer)
        return answer

    def unapplied(self) -> Json:
        """Leave one attempt that the provider refused, settled in a session of its own."""
        answer = self.request("refused")
        with self.session() as controller:
            self.confirm(controller, answer["intent"], self.part("read-back"))
        return answer

    def replan(self) -> None:
        """Plan the same merge again on a base that moved."""
        self.world.advance()
        with self.session() as controller:
            tree = controller.plan_at(controller.lease.read()["stage"], self.world.tip).tree
            controller.replan_merge(self.world.tip, tree)

    # What the record says

    def operations(self) -> dict[str, Json]:
        return self.world.record().get("recovery_operations", {})

    def attempts(self) -> list[Json]:
        return sorted(self.operations().values(), key=lambda row: row["prepared_at"])

    def latest(self) -> Json:
        rows = self.attempts()
        self.assertTrue(rows, "the delivery record holds no recovery operation")
        return rows[-1]

    def states(self) -> list[str]:
        return [row["state"] for row in self.attempts()]

    def assert_consistent(self) -> None:
        """Every record is valid, and an operation is open exactly while its effect is pending."""
        operations, pending = self.operations(), self.world.record()["pending_provider_effects"]
        for key, row in operations.items():
            recovery_decision.validate_record(row)
            self.assertEqual(recovery_decision.operation_key(row["identity"]), key)
        waiting = [row["operation"]["payload_digest"] for row in operations.values() if row["state"] in OPEN]
        self.assertEqual(sorted(waiting), sorted(pending))

    @contextlib.contextmanager
    def writes_nothing(self) -> Iterator[None]:
        before, submissions = self.world.path.read_bytes(), len(self.receiver.submissions)
        yield
        self.assertEqual(self.world.path.read_bytes(), before)
        self.assertEqual(len(self.receiver.submissions), submissions)

    def assert_blocked(self, call: Callable[..., Any], *arguments: Any, **options: Any) -> Blocked:
        """Expect a refusal that changes nothing and carries no decision."""
        with self.writes_nothing(), self.assertRaises(Blocked) as caught:
            call(*arguments, **options)
        self.assertFalse(hasattr(caught.exception, "decision"), "an ordinary refusal carries no decision")
        return caught.exception

    def assert_invalid(self, call: Callable[..., Any], *arguments: Any, **options: Any) -> ValueError:
        """Expect a refusal of values that may neither be copied nor printed."""
        with self.writes_nothing():
            try:
                call(*arguments, **options)
            except ValueError as error:
                return error
            except (RecursionError, KeyError, Blocked) as error:
                self.fail(f"{type(error).__name__} instead of a refused argument")
        self.fail("the argument was accepted")

    def assert_stopped(self, call: Callable[..., Any], *arguments: Any, reason: str,
                       next_action: str | None = None, key: Any = MISSING, **options: Any) -> Json:
        """Expect a stop that changes nothing and returns the decision with the operation key."""
        stop = getattr(delivery_controller, "RecoveryStop", None)
        self.assertIsNotNone(stop, "the controller defines no RecoveryStop")
        self.assertTrue(issubclass(stop, Blocked))
        with self.writes_nothing(), self.assertRaises(stop) as caught:
            call(*arguments, **options)
        decision = caught.exception.decision
        self.assertEqual((decision["kind"], decision["decision"], decision["reason"]),
                         ("recovery_decision", "stop", reason))
        self.assertFalse(decision["submission_allowed"])
        if next_action is not None:
            self.assertEqual(decision["next_action"], next_action)
        if key is not MISSING:
            self.assertEqual(decision["operation_key"], key)
        return decision


# The present behavior

class PresentBehaviorTests(GuardCase):
    """What every delivery without the new part does, before and after the guard exists."""

    def test_ordinary_request_saves_one_effect_and_returns_the_exact_answer(self) -> None:
        before, pull = self.world.record(), self.world.pull
        intent = {"stage": "integration", "action": "merge", "repository": REPOSITORY, "number": 1,
                  "branch": pull.branch, "head": pull.head, "original_base": "dev", "target": "dev",
                  "target_tip": self.world.tip, "tree": before["intent"]["expected_tree"]}

        with self.session() as controller:
            answer = self.begin(controller)

        self.assertEqual(answer, {
            "action": "merge", "intent": intent,
            "argv": ("gh", "api", "--hostname", "github.com", "--method", "PUT",
                     f"repos/{REPOSITORY}/pulls/1/merge", "--raw-field", f"sha={pull.head}",
                     "--raw-field", "merge_method=merge"),
            "github": {"repository_full_name": REPOSITORY, "pr_number": 1, "expected_head_sha": pull.head,
                       "merge_method": "merge"}})
        self.assertEqual(self.world.record(), {
            **before, "pending_provider_effects": {payload_digest(intent): intent},
            "provider_retry_deadlines": {}})

    def test_second_ordinary_request_is_refused_while_one_is_pending(self) -> None:
        with self.session() as controller:
            self.begin(controller)
            self.assertIn("pending provider effect", str(self.assert_blocked(self.begin, controller)))
        with self.session() as controller:
            self.assertIn("pending provider effect", str(self.assert_blocked(self.begin, controller)))
            self.assert_blocked(controller.publication_command, self.world.pull, self.world.tip)

    def test_applied_ordinary_merge_is_accepted_by_read_back_and_a_repeat_writes_nothing(self) -> None:
        with self.session() as controller:
            self.begin(controller)
        before, merged = self.world.record(), self.world.land()

        with self.session() as controller:
            self.assertEqual(self.read_back(controller, merged), merged.merge_commit)
            self.assert_blocked(self.read_back, controller, merged)

        receipt = {"stage": "integration", "intent": before["intent"], "evidence": {
            **asdict(merged), "accepted_target": merged.merge_commit, "observed_target": merged.merge_commit,
            "retarget": None}}
        self.assertEqual(self.world.record(), {
            **before, "stage": "finalization", "intent": None, "receipts": [*before["receipts"], receipt],
            "pending_provider_effects": {}, "provider_retry_deadlines": {}})

    def test_ordinary_nonapplication_is_recorded_and_allows_three_requests_in_one_session(self) -> None:
        before = self.world.record()
        with self.session() as controller:
            for _ in range(3):
                intent = self.begin(controller)["intent"]
                self.confirm(controller, intent)
            self.assertIn("attempt limit", str(self.assert_blocked(self.begin, controller)))
        error = {"operation": intent, "outcome": "transient-no-effect", "retry_not_before": None}
        self.assertEqual(self.world.record(), {
            **before, "pending_provider_effects": {}, "provider_retry_deadlines": {},
            "recovered_errors": [error] * 3})

    def test_ordinary_recovery_reads_back_once_and_replays_without_a_write(self) -> None:
        with self.session() as controller:
            self.begin(controller)
        merged = self.world.land()
        with self.session(recovering=True) as controller:
            report = controller.reconcile_recovered(merged, self.world.tip)
            self.assertEqual((report["status"], report["replayed"]), ("resolved", False))
            with self.writes_nothing():
                report = controller.reconcile_recovered(merged, self.world.tip)
        self.assertEqual((report["status"], report["replayed"]), ("resolved", True))

    def test_ordinary_delivery_never_loads_the_recovery_modules(self) -> None:
        with mock.patch.dict(sys.modules, {"recovery_decision": None, "recovery_runtime": None}):
            with self.session() as controller:
                self.confirm(controller, self.begin(controller)["intent"])
                controller.publication_command(self.world.pull, self.world.tip)
                self.begin(controller)
                self.read_back(controller, self.world.land())
        self.assertNotIn("recovery_operations", self.world.record())

        program = ("import runpy, sys; sys.path.insert(0, sys.argv[1]); "
                   "runpy.run_path(sys.argv[1] + '/delivery-session.py', run_name='loaded'); "
                   "print(sorted(name for name in sys.modules if name.startswith('recovery_')))")
        loaded = subprocess.run([sys.executable, "-I", "-B", "-c", program, str(SCRIPTS)],
                                text=True, capture_output=True, check=True).stdout
        self.assertEqual(loaded.strip(), "[]")

    def test_state_module_imports_only_the_files_that_copied_lists_name(self) -> None:
        tree = ast.parse((SCRIPTS / "delivery_state.py").read_text(encoding="utf-8"))
        names = {node.module if isinstance(node, ast.ImportFrom) else alias.name for node in ast.walk(tree)
                 if isinstance(node, (ast.Import, ast.ImportFrom)) for alias in node.names}
        own = {name for name in names if (SCRIPTS / f"{name}.py").exists()}
        self.assertEqual(own, {"delivery_locks", "finalization_support", "finalization_archive",
                               "testing_policy", "delivery_workspace"})

    def test_ordinary_session_refusal_has_only_its_text(self) -> None:
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            status = SESSION.refuse(Blocked("a reason"))
        self.assertEqual((status, json.loads(printed.getvalue())), (1, {"ok": False, "error": "a reason"}))


class PresentStackTests(GuardCase):
    make_world = staticmethod(stack_world)

    def test_ordinary_retarget_is_accepted_and_followed_by_its_merge(self) -> None:
        before = self.world.record()
        with self.session() as controller:
            answer = self.begin(controller)
            self.assertEqual((answer["action"], answer["github"]), (
                "retarget", {"repository_full_name": REPOSITORY, "pr_number": 2, "base_branch": "dev"}))
            retargeted = replace(self.world.pull, base="dev")
            self.assertIsNone(self.read_back(controller, retargeted))
            shown = {name: value for name, value in asdict(retargeted).items()
                     if name not in ("merge_commit", "merged_at")}
            self.assertEqual(self.world.record(), {
                **before, "intent": {**before["intent"], "retarget": shown},
                "pending_provider_effects": {}, "provider_retry_deadlines": {}})
            self.assertEqual(self.begin(controller, pull=retargeted)["action"], "merge")


# The provider identity

class RequestIdentityTests(GuardCase):
    def test_every_action_and_stage_has_the_recorded_identity(self) -> None:
        with self.session() as controller:
            for action, stage in itertools.product(("retarget", "merge", "push", "create"),
                                                   delivery_state.STAGES):
                with self.subTest(action=action, stage=stage):
                    intent = intent_of(action, stage=stage)
                    before = copy.deepcopy(intent)
                    self.assertEqual(controller.request_identity(intent), expected_identity(intent))
                    self.assertEqual(intent, before)

    def test_new_plan_keeps_the_identity(self) -> None:
        with self.session() as controller:
            first = controller.request_identity(intent_of())
            moved = controller.request_identity(intent_of(target_tip="d" * 40, tree="e" * 40,
                                                          original_base="dev"))
        self.assertEqual(first, moved)

    def test_two_requests_never_share_an_identity(self) -> None:
        requests = {
            "creation": intent_of("create"),
            "creation from another branch": intent_of("create", branch="feature/y"),
            "creation on another base": intent_of("create", target="release"),
            "creation of another head": intent_of("create", head="d" * 40),
            "creation in another repository": intent_of("create", repository="example/other"),
            "creation in another stage": intent_of("create", stage="closure"),
            "creation with the target of a push": intent_of("create", target="feature/x"),
            "push": intent_of("push"),
            "push of another branch": intent_of("push", branch="feature/y", target="feature/y"),
            "merge": intent_of("merge"), "merge of another number": intent_of("merge", number=31),
            "retarget": intent_of("retarget"),
            "branch with an at sign": intent_of("create", branch="feature@x"),
            "branch with a number sign": intent_of("create", branch="feature#7"),
            "branch outside ASCII": intent_of("create", branch="feature/\u00fc"),
            "branch with a combining mark": intent_of("create", branch="feature/u\u0308")}
        with self.session() as controller:
            found = {name: controller.request_identity(intent) for name, intent in requests.items()}
        for name, intent in requests.items():
            with self.subTest(request=name):
                self.assertEqual(found[name], expected_identity(intent))
        self.assertEqual(len({row["operation_id"] for row in found.values()}), len(requests))
        references = {(row["external_reference"], requests[name]["stage"]) for name, row in found.items()}
        self.assertEqual(len(references), len(requests))

    def test_number_is_null_exactly_for_push_and_creation(self) -> None:
        wrong = [("push", 7), ("create", 7), ("retarget", None), ("merge", None),
                 *itertools.product(("merge", "push"), (0, -1, True, False, 7.0, "7"))]
        with self.session() as controller:
            for action, number in wrong:
                intent = intent_of(action, number=number)
                with self.subTest(action=action, number=number):
                    self.assert_invalid(controller.request_identity, intent)
                    self.assert_invalid(controller.recovery_attempts, intent)
                    self.assert_invalid(controller.authorize_attempt, intent, self.part())

    def test_other_fields_actions_and_stages_are_refused(self) -> None:
        complete = intent_of()
        wrong: dict[str, Any] = {
            f"without {name}": {key: value for key, value in complete.items() if key != name}
            for name in complete}
        wrong.update({
            "further field": {**complete, "note": "text"}, "unknown action": intent_of(action="close"),
            "unknown stage": intent_of(stage="review"), "null": None, "list": [complete], "text": "merge",
            "push to another branch": intent_of("push", target="main")})
        with self.session() as controller:
            for name, intent in wrong.items():
                with self.subTest(intent=name):
                    self.assert_invalid(controller.request_identity, intent)

    def test_text_that_could_join_to_another_target_is_refused(self) -> None:
        wrong = {"colon in a branch": intent_of("create", branch="feature:x"),
                 "colon in a target": intent_of("create", target="main:x"),
                 "number in a repository": intent_of("create", repository="example/delivery#7"),
                 "branch in a repository": intent_of("create", repository="example/delivery@x"),
                 "colon in a repository": intent_of("create", repository="example/delivery:x"),
                 "short head": intent_of(head="abc"), "head with a further part": intent_of(head=f"{OID}:x")}
        with self.session() as controller:
            for name, intent in wrong.items():
                with self.subTest(intent=name):
                    self.assert_invalid(controller.request_identity, intent)

    def test_unreadable_values_are_refused_without_a_printout(self) -> None:
        with self.session() as controller:
            for (name, value), field in itertools.product(malformed().items(), (None, *intent_of())):
                with self.subTest(value=name, field=field):
                    intent = value if field is None else {**intent_of(), field: value}
                    self.assert_invalid(controller.request_identity, intent)


# Submission

class SubmissionTests(GuardCase):
    def test_first_request_returns_the_present_answer_with_key_and_attempt(self) -> None:
        with self.session() as controller:
            ordinary = self.begin(controller)
        self.world.reset()

        with self.session() as controller:
            answer = self.begin(controller, self.part())

        key = recovery_decision.operation_key(self.latest()["identity"])
        self.assertEqual(answer, {**ordinary, "operation_key": key, "attempt": 1})

    def test_saved_record_names_the_request_and_every_supplied_fact(self) -> None:
        part = self.part()
        before = copy.deepcopy(part)
        with self.session() as controller:
            intent = self.begin(controller, part)["intent"]
        self.assertEqual(part, before)

        row, identity = self.latest(), expected_identity(intent)
        self.assert_consistent()
        self.assertEqual(row["identity"], {
            "project_id": PROJECT, "task_id": TASK, "assignment_id": self.world.binding.key,
            "role": "provider", "attempt_id": f"{identity['operation_id']}.1",
            "operation_id": identity["operation_id"]})
        self.assertEqual(row["operation"], {
            "type": "provider", "target": identity["target"], "payload_digest": payload_digest(intent),
            "external_reference": known(identity["external_reference"])})
        self.assertEqual((row["state"], row["revision"], row["lineage"], row["evidence"]),
                         ("uncertain", 2, None, None))
        self.assertEqual(row["grant"], {name: part["grant"][name]
                                        for name in ("grant_id", "expires_at", "authority")})
        for name in ("policy_generation", "artifact", "obligations", "repair_budget", "review",
                     "cost_reference", "measurements"):
            self.assertEqual(row[name], part[name], name)
        pinned = canonical_digest(self.pin)
        self.assertEqual(row["pin"], known({"digest": pinned, "release": "release-1"}))
        self.assertEqual(row["snapshot"], {**part["snapshot"], "runtime": known(pinned)})
        self.assertIsNotNone(row["expected_effect"]["value"])
        self.assertLess(row["prepared_at"], row["updated_at"])
        self.assertGreater(row["prepared_at"], stamp(START))

    def test_effect_and_intent_are_saved_together_before_the_request_is_returned(self) -> None:
        original = delivery_state.replace_durably
        seen: list[tuple[int, list[str]]] = []

        def watched(path: Path, *arguments: Any, **options: Any) -> None:
            original(path, *arguments, **options)
            if path == self.world.path:
                seen.append((len(self.world.record()["pending_provider_effects"]), self.states()))

        with mock.patch.object(delivery_state, "replace_durably", watched), self.session() as controller:
            self.begin(controller, self.part())
        self.assertEqual(seen, [(1, ["prepared"]), (1, ["uncertain"])])

    def test_present_checks_still_refuse_and_use_no_attempt(self) -> None:
        with self.session() as controller:
            policy = {**self.world.policy(), "allow_merge_commit": False}
            self.assert_blocked(controller.begin_publication, self.world.pull, self.world.tip, policy,
                                recovery=self.part())
            self.assert_blocked(self.begin, controller, self.part(), pull=replace(self.world.pull, draft=True))
            controller.release_integration()
            error = self.assert_blocked(self.begin, controller, self.part())
            self.assertEqual(getattr(error, "code", None), "integration-lock-required")
        self.assertEqual(self.operations(), {})

    def test_submit_grant_that_does_not_count_gives_no_request(self) -> None:
        hour = timedelta(hours=1)
        grants = {
            "grant_missing": None,
            "grant_expired": self.grant(expires_at=stamp(START)),
            "grant_not_started": self.grant(issued_at=stamp(START + hour), expires_at=stamp(START + 2 * hour)),
            "grant_revoked": self.grant(revoked=True)}
        mismatches = {"a read-back grant": self.grant("read-back"),
                      "another project": self.grant(project_id="other"),
                      "another pull request": self.grant(target=f"{REPOSITORY}#2:dev"),
                      "another base": self.grant(target=f"{REPOSITORY}#1:main"),
                      "another policy": self.grant(policy_generation=POLICY + 1)}
        with self.session() as controller:
            for reason, grant in grants.items():
                with self.subTest(reason=reason):
                    self.assert_stopped(self.begin, controller, self.part(grant=grant), reason=reason,
                                        next_action="obtain_submit_grant", key=None)
            for name, grant in mismatches.items():
                with self.subTest(grant=name):
                    self.assert_stopped(self.begin, controller, self.part(grant=grant), reason="grant_mismatch")
            self.assert_stopped(self.begin, controller, self.part(policy_generation=unknown()),
                                reason="grant_mismatch")
            self.assertEqual(self.begin(controller, self.part())["attempt"], 1)

    def test_grant_that_ends_between_two_requests_stops_the_second(self) -> None:
        self.unapplied()
        grant = self.grant()
        self.clock.advance(3600)
        with self.session() as controller:
            self.assert_stopped(self.begin, controller, self.part(grant=grant), reason="grant_expired")

    def test_research_needs_a_known_reservation_and_no_purpose_replaces_the_grant(self) -> None:
        with self.session() as controller:
            for reservation, reason in ((unknown(), "reservation_unknown"),
                                        (known("0.00"), "reservation_exhausted")):
                part = self.part(purpose="research", remaining_reservation=reservation)
                self.assert_stopped(self.begin, controller, part, reason=reason, next_action="owner_decision")
            for purpose in ("ordinary", "protective", "research"):
                self.assert_stopped(self.begin, controller, self.part(purpose=purpose, grant=None),
                                    reason="grant_missing")
            self.begin(controller, self.part(purpose="protective", remaining_reservation=unknown()))

    def test_authorization_gives_the_decision_without_a_write(self) -> None:
        with self.session() as controller:
            intent = controller.checked_publication(self.world.pull, self.world.tip)
            part = self.part()
            before = copy.deepcopy((intent, part))
            with self.writes_nothing():
                allowed = controller.authorize_attempt(intent, part)
                refused = controller.authorize_attempt(intent, self.part(grant=None))
                again = controller.authorize_attempt(intent, part)
        self.assertEqual((intent, part), before)
        self.assertEqual((allowed["decision"], allowed["reason"], allowed["submission_allowed"]),
                         ("rerun", "first_attempt", True))
        self.assertEqual((refused["decision"], refused["reason"], refused["submission_allowed"]),
                         ("stop", "grant_missing", False))
        self.assertEqual(again, allowed)

    def test_saved_attempts_are_copies_in_order(self) -> None:
        intent = self.unapplied()["intent"]
        self.request()
        with self.session() as controller:
            attempts = controller.recovery_attempts(intent)
            self.assertEqual([row["identity"]["attempt_id"][-2:] for row in attempts], [".1", ".2"])
            self.assertEqual([row["state"] for row in attempts], ["verified-unapplied", "uncertain"])
            self.assertEqual(attempts[1]["lineage"], recovery_decision.operation_key(attempts[0]["identity"]))
            with self.writes_nothing():
                attempts[0]["identity"]["attempt_id"] = "changed"
                attempts.clear()
            self.assertEqual(len(controller.recovery_attempts(intent)), 2)
            self.assertEqual(controller.recovery_attempts(intent_of("create")), [])


class RuntimeTests(GuardCase):
    """The controller compares the program that really runs here with the pin."""

    def assert_runtime(self, reason: str, pin: Any = MISSING) -> None:
        part = self.part() if pin is MISSING else self.part(pin=pin)
        with self.session() as controller:
            self.assert_stopped(self.begin, controller, part, reason=reason, next_action="restore_runtime")

    def test_changed_or_unmeasured_runtime_gives_no_request(self) -> None:
        self.change_runtime()
        self.assert_runtime("runtime_changed")
        self.restore_runtime()
        self.probe_answers["harness"] = known("harness 2.0")
        self.assert_runtime("runtime_changed")
        self.probe_answers["harness"] = unknown("no answer")
        self.assert_runtime("runtime_unknown")
        self.assert_runtime("runtime_unknown", pin=None)

    def test_helper_with_equal_bytes_at_another_place_is_not_the_one_that_runs(self) -> None:
        other = self.runtime / "delivery_controller.py"
        shutil.copy2(SCRIPTS / "delivery_controller.py", other)
        self.assert_runtime("runtime_changed", pin=self.new_pin(other))

    def test_helper_that_this_process_does_not_know_is_unknown(self) -> None:
        other = self.runtime / "foreign-helper.py"
        other.write_text("pass\n", encoding="utf-8")
        self.assert_runtime("runtime_unknown", pin=self.new_pin(SCRIPTS / "delivery_controller.py", other))

    def test_relocated_helper_that_is_not_loaded_is_not_the_one_that_would_run(self) -> None:
        name = "scoped-verification.py"
        loaded = {Path(getattr(module, "__file__", None) or "").name for module in list(sys.modules.values())}
        self.assertNotIn(name, loaded)
        other = self.runtime / name
        shutil.copy2(SCRIPTS / name, other)
        self.assert_runtime("runtime_changed", pin=self.new_pin(SCRIPTS / "delivery_controller.py", other))

    def test_shared_pin_with_the_directory_and_another_helper_in_it_is_measured(self) -> None:
        self.pin = self.new_pin(SCRIPTS / "delivery_controller.py", SCRIPTS / "scoped-verification.py", SCRIPTS)
        self.assertEqual(self.request().get("attempt"), 1)

    def test_statement_of_the_caller_about_the_runtime_has_no_effect(self) -> None:
        part = self.part()
        part["snapshot"]["runtime"] = known(digest("claimed"))
        with self.session() as controller:
            self.begin(controller, part)
        self.assertEqual(self.latest()["snapshot"]["runtime"], known(canonical_digest(self.pin)))

        self.world.reset()
        self.change_runtime()
        part["snapshot"]["runtime"] = known(canonical_digest(self.pin))
        with self.session() as controller:
            self.assert_stopped(self.begin, controller, part, reason="runtime_changed")

    def test_second_attempt_stays_with_the_pin_of_the_first(self) -> None:
        self.unapplied()
        self.change_runtime()
        self.assert_runtime("runtime_changed")
        self.assert_runtime("runtime_changed", pin=self.new_pin(release="release-2"))
        self.restore_runtime()
        self.assertEqual(self.request()["attempt"], 2)


class PartShapeTests(GuardCase):
    """A part is refused as a whole before anything is copied, measured or written."""

    def test_missing_or_further_field_and_another_version_are_refused(self) -> None:
        part = self.part()
        wrong: dict[str, Any] = {f"without {name}": {key: value for key, value in part.items() if key != name}
                                 for name in part}
        for name in ("identity", "attempt_id", "runtime", "evidence", "now", "state", "grants"):
            wrong[f"with {name}"] = {**part, name: None}
        wrong.update({
            "another kind": {**part, "kind": "recovery_request"},
            "text version": {**part, "schema_version": "1"}, "boolean version": {**part, "schema_version": True},
            "null": None, "list": [part], "text": "part", "purpose": {**part, "purpose": "other"},
            "plain policy": {**part, "policy_generation": POLICY},
            "short snapshot": {**part, "snapshot": {"inputs": known(digest("inputs"))}},
            "repeated obligation": {**part, "obligations": part["obligations"] * 2}})
        with self.session() as controller:
            for name, value in wrong.items():
                with self.subTest(part=name):
                    self.assert_invalid(controller.authorize_attempt, intent_of(), value)
            error = self.assert_invalid(controller.authorize_attempt, intent_of(), {**part, "schema_version": 2})
        self.assertEqual(str(error), "unsupported-version")

    def test_unreadable_value_at_every_place_is_refused(self) -> None:
        part = self.part()
        with self.session() as controller:
            for path, (name, value) in itertools.product(places(part), malformed().items()):
                with self.subTest(path=path, value=name):
                    self.assert_invalid(controller.authorize_attempt, intent_of(), replaced(part, path, value))

    def test_every_action_checks_the_part_before_it_writes(self) -> None:
        wrong = {"pin": "text", "obligations": "text", "grant": {"grant_id": "only"}, "snapshot": None}
        with self.session() as controller:
            for name, value in wrong.items():
                with self.subTest(action="begin", field=name):
                    self.assert_invalid(self.begin, controller, self.part(**{name: value}))
        intent = self.request("refused")["intent"]
        parts = {name: self.part("read-back", **{name: value}) for name, value in wrong.items()}
        with self.session() as controller:
            for name, part in parts.items():
                with self.subTest(action="confirm", field=name):
                    self.assert_invalid(self.confirm, controller, intent, part)
        with self.session(recovering=True) as controller:
            for name, part in parts.items():
                with self.subTest(action="recover", field=name):
                    self.assert_invalid(controller.reconcile_recovered, self.world.pull, self.world.tip,
                                        outcome="transient-no-effect", recovery=part)
        merged = self.world.land()
        with self.session() as controller:
            for name, part in parts.items():
                with self.subTest(action="read back", field=name):
                    self.assert_invalid(self.read_back, controller, merged, part)

    def test_part_above_its_size_limit_is_refused_before_a_write(self) -> None:
        def sized(size: int) -> Json:
            """Return a part whose canonical JSON has exactly this many bytes."""
            part = self.part(review=known("\u00fc"))
            text = json.dumps(part, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            part["review"] = known("\u00fc" + "x" * (size - len(text.encode())))
            return part

        limit = 64 * 1024
        with self.session() as controller:
            for size in (limit + 1, 4 * 1024 * 1024):
                with self.subTest(size=size):
                    error = self.assert_invalid(self.begin, controller, sized(size))
                    self.assertIn(str(limit), str(error))
            self.assertEqual(self.begin(controller, sized(limit))["attempt"], 1)

    def test_part_of_another_project_or_task_never_continues_an_attempt(self) -> None:
        self.unapplied()
        with self.session() as controller:
            for changes in ({"project_id": "other-project", "grant": self.grant(project_id="other-project")},
                            {"task_id": "other-task"}):
                with self.subTest(changes=sorted(changes)):
                    self.assert_invalid(self.begin, controller, self.part(**changes))

    def test_missing_recovery_module_stops_the_part_without_a_write(self) -> None:
        for name in ("recovery_decision", "recovery_runtime"):
            with self.subTest(module=name), mock.patch.dict(sys.modules, {name: None}):
                with self.session() as controller:
                    self.assert_blocked(self.begin, controller, self.part())


# Interruption

class InterruptionTests(GuardCase):
    """The process ends at any point between the preparation and the settled record."""

    def crash(self, act: Callable[[], Any], point: tuple[int, str]) -> bool:
        """Run a step that ends around one write, and tell whether it got that far."""
        with mock.patch.object(delivery_state, "replace_durably", Writes(self.world.path, point)):
            try:
                act()
            except Crash:
                return True
        return False

    def start_guarded(self) -> None:
        with self.session() as controller:
            self.begin(controller, self.part())

    def pending_intent(self) -> Json:
        intent, = self.world.record()["pending_provider_effects"].values()
        return intent

    def assert_recoverable(self, state: str) -> None:
        """The record alone tells what was intended and what is still owed."""
        self.assert_consistent()
        row, part = self.latest(), self.part()
        self.assertEqual(row["state"], state)
        self.assertEqual((row["operation"]["target"], row["operation"]["payload_digest"]),
                         (self.target(), payload_digest(self.pending_intent())))
        self.assertEqual((row["artifact"], row["obligations"]), (part["artifact"], part["obligations"]))

    def assert_no_second_request(self) -> None:
        """No later session sends anything, whatever submit grant it has."""
        key = recovery_decision.operation_key(self.latest()["identity"])
        for _ in range(3):
            with self.session() as controller:
                self.assert_stopped(self.begin, controller, self.part(), reason="effect_unknown", key=key)
                self.assert_blocked(self.begin, controller)
                self.assert_blocked(controller.publication_command, self.world.pull, self.world.tip)

    def test_crash_before_the_first_write_leaves_the_record_and_the_grant(self) -> None:
        part = self.part()

        def act() -> None:
            with self.session() as controller:
                self.begin(controller, part)

        with self.writes_nothing():
            self.assertTrue(self.crash(act, (1, "before")))
        with self.session() as controller:
            self.assertEqual(self.begin(controller, part)["attempt"], 1)

    def test_crash_at_each_later_write_keeps_target_payload_reference_and_obligations(self) -> None:
        for point, state in (((1, "after"), "prepared"), ((2, "before"), "prepared"), ((2, "after"), "uncertain")):
            with self.subTest(point=point):
                self.world.reset()
                self.assertTrue(self.crash(self.start_guarded, point))
                self.assert_recoverable(state)
                self.assert_no_second_request()
                self.assertEqual(self.receiver.submissions, [])

    def test_clock_that_goes_back_between_the_writes_returns_no_request(self) -> None:
        with self.session() as controller:
            controller.wall_clock = itertools.count(START.timestamp() + 60, -1).__next__
            with self.assertRaises(Blocked) as caught:
                self.begin(controller, self.part())
        self.assert_recoverable("prepared")
        self.assertIn(recovery_decision.operation_key(self.latest()["identity"]), str(caught.exception))
        self.clock.advance(120)
        self.assert_no_second_request()
        with self.session() as controller:
            self.confirm(controller, self.pending_intent(), self.part("read-back"))
        self.assertEqual(self.states(), ["verified-unapplied"])
        self.assertEqual(self.request()["attempt"], 2)

    def test_no_further_write_happens_before_the_request_is_returned(self) -> None:
        self.assertFalse(self.crash(self.start_guarded, (3, "before")))
        self.assertEqual(self.states(), ["uncertain"])

    def test_every_unknown_outcome_keeps_the_count_until_proof_and_permission(self) -> None:
        for fault in ("lost_reply", "timeout_applied", "timeout_unapplied", "stop_before"):
            with self.subTest(fault=fault):
                self.world.reset()
                self.request(fault)
                self.assert_recoverable("uncertain")
                self.assert_no_second_request()

    def test_attempt_that_was_only_prepared_can_be_settled_in_both_ways(self) -> None:
        for applied in (True, False):
            with self.subTest(applied=applied):
                self.world.reset()
                self.assertTrue(self.crash(self.start_guarded, (1, "after")))
                self.assertEqual(self.states(), ["prepared"])
                with self.session() as controller:
                    if applied:
                        self.read_back(controller, self.world.land(), self.part("read-back"))
                    else:
                        self.confirm(controller, self.pending_intent(), self.part("read-back"))
                self.assertEqual(self.states(), ["applied" if applied else "verified-unapplied"])
                self.assert_consistent()
        self.assertEqual(self.request()["attempt"], 2)

    def test_second_request_needs_nonapplication_and_a_new_submit_grant(self) -> None:
        answer = self.request("timeout_unapplied")
        self.assertEqual(self.receiver.observe(answer)["state"], "absent")
        used = self.latest()["grant"]["grant_id"]
        with self.session() as controller:
            self.assert_stopped(self.begin, controller, self.part(), reason="effect_unknown",
                                next_action="obtain_read_back_grant")
            self.confirm(controller, answer["intent"], self.part("read-back"))
        with self.session() as controller:
            self.assert_stopped(self.begin, controller, self.part(grant=None), reason="grant_missing")
            self.assert_stopped(self.begin, controller, self.part(grant=self.grant(grant_id=used)),
                                reason="grant_used", key=answer["operation_key"])
        self.assertEqual(len(self.receiver.submissions), 1)
        second = self.request()
        self.assertEqual((second["attempt"], len(self.receiver.submissions), len(self.receiver.effects)),
                         (2, 2, 1))
        self.assertNotEqual(second["operation_key"], answer["operation_key"])

    def test_five_sessions_without_a_valid_grant_send_nothing(self) -> None:
        key = self.unapplied()["operation_key"]
        grants = {"grant_expired": {"expires_at": stamp(START)}, "grant_revoked": {"revoked": True},
                  "grant_missing": None}
        for reason, changes in grants.items():
            for number in range(5):
                with self.subTest(reason=reason, session=number), self.session() as controller:
                    grant = None if changes is None else self.grant(**changes)
                    self.assert_stopped(self.begin, controller, self.part(grant=grant), reason=reason,
                                        next_action="obtain_submit_grant", key=key)
        self.assertEqual(len(self.receiver.submissions), 1)

    def test_three_attempts_are_the_limit_over_sessions_and_a_new_plan(self) -> None:
        self.unapplied()
        self.replan()
        self.unapplied()
        self.assertTrue(self.crash(self.start_guarded, (1, "after")))  # Only prepared, and it counts too.
        with self.session() as controller:
            self.confirm(controller, self.pending_intent(), self.part("read-back"))
        self.replan()
        key = recovery_decision.operation_key(self.latest()["identity"])
        for _ in range(2):
            with self.session() as controller:
                self.assert_stopped(self.begin, controller, self.part(), reason="attempt_limit",
                                    next_action="owner_decision", key=key)
        self.assertEqual((len(self.operations()), len(self.receiver.submissions)), (3, 2))
        with self.session() as controller:
            current = controller.publication_intent("integration", controller.pending_merge(), "merge")
            self.assertEqual(len(controller.recovery_attempts(current)), 3)

    def test_limit_of_one_session_is_still_checked(self) -> None:
        with self.session() as controller:
            for _ in range(3):
                self.confirm(controller, self.begin(controller, self.part())["intent"], self.part("read-back"))
            with self.writes_nothing(), self.assertRaises(Blocked):
                self.begin(controller, self.part())

    def test_new_plan_keeps_the_guard_and_binds_the_new_payload(self) -> None:
        first = self.unapplied()
        self.replan()
        with self.session() as controller:
            self.assertIn(first["operation_key"], str(self.assert_blocked(self.begin, controller)))
            self.assert_stopped(self.begin, controller, self.part(grant=None), reason="grant_missing")
        second = self.request()
        self.assertEqual(second["attempt"], 2)
        self.assertNotEqual(second["intent"]["target_tip"], first["intent"]["target_tip"])
        self.assertEqual(self.latest()["operation"]["payload_digest"], payload_digest(second["intent"]))
        self.assert_consistent()

    def test_provider_delay_is_kept_and_uses_no_attempt(self) -> None:
        answer = self.request("refused")
        with self.session() as controller:
            self.confirm(controller, answer["intent"], self.part("read-back"), retry_after=600)
        with self.session() as controller:
            self.assertIn("retry delay", str(self.assert_blocked(self.begin, controller, self.part())))
        self.clock.advance(600)
        self.assertEqual(self.request()["attempt"], 2)

    def test_expired_grant_returns_the_pending_key_and_read_back_stays_possible(self) -> None:
        answer = self.request("lost_reply")
        self.clock.advance(3600)
        later = self.grant("read-back", issued_at=stamp(START), expires_at=stamp(START + timedelta(hours=3)))
        with self.session() as controller:
            self.assert_stopped(self.begin, controller, self.part(), reason="effect_unknown",
                                next_action="obtain_read_back_grant", key=answer["operation_key"])
            self.read_back(controller, self.world.land(), self.part(grant=later))
        self.assertEqual(self.states(), ["applied"])

    def test_changed_runtime_stops_the_request_and_never_the_read_back(self) -> None:
        answer = self.request("timeout_unapplied")
        self.change_runtime()
        refusal = AssertionError("a read-back measured the runtime")
        with self.session() as controller:
            self.assert_stopped(self.begin, controller, self.part(), reason="effect_unknown",
                                key=answer["operation_key"])
            self.assertEqual(self.pending_intent(), answer["intent"])
            with mock.patch.object(recovery_runtime, "measure", side_effect=refusal):
                self.confirm(controller, answer["intent"], self.part("read-back"))
        with self.session() as controller:
            self.assert_stopped(self.begin, controller, self.part(), reason="runtime_changed",
                                next_action="restore_runtime", key=answer["operation_key"])
        self.restore_runtime()
        self.request("lost_reply")
        self.change_runtime()
        with self.session() as controller:
            self.read_back(controller, self.world.land(), self.part("read-back"))
        self.assertEqual(self.states(), ["verified-unapplied", "applied"])


# Settlement

class SettlementTests(GuardCase):
    def assert_applied(self, answer: Json) -> None:
        row = self.latest()
        self.assert_consistent()
        self.assertEqual((row["state"], recovery_decision.operation_key(row["identity"])),
                         ("applied", answer["operation_key"]))
        self.assertTrue(row["evidence"]["authoritative"])
        self.assertIn(f"{REPOSITORY}#{self.world.pull.number}", row["evidence"]["reference"])
        self.assertEqual(self.world.record()["pending_provider_effects"], {})

    def test_lost_reply_is_settled_once_and_a_repeat_writes_nothing(self) -> None:
        for guarded in (True, False):
            with self.subTest(read_back_with_the_part=guarded):
                part = self.part("read-back") if guarded else MISSING
                self.world.reset()
                self.receiver = FakeReceiver(self.clock)
                answer = self.request("lost_reply")
                self.assertEqual(self.receiver.observe(answer)["effects"], [answer.get("operation_key")])
                merged = self.world.land()
                with self.session() as controller:
                    self.assertEqual(self.read_back(controller, merged, part), merged.merge_commit)
                self.assert_applied(answer)
                self.assertEqual(self.world.record()["stage"], "finalization")
                with self.session() as controller, self.writes_nothing(), self.assertRaises(Blocked):
                    self.read_back(controller, merged, part)
                with self.session(recovering=True) as controller, self.writes_nothing():
                    report = controller.reconcile_recovered(merged, self.world.tip, **self.options(part))
                self.assertEqual((report["status"], report["replayed"]), ("resolved", True))
                self.assertEqual((len(self.receiver.submissions), len(self.receiver.effects)), (1, 1))

    def test_nonapplication_is_settled_with_and_without_the_part(self) -> None:
        for part in (self.part("read-back"), MISSING):
            with self.subTest(with_the_part=part is not MISSING):
                self.world.reset()
                answer = self.request("refused")
                with self.session() as controller:
                    self.assertIsNone(self.confirm(controller, answer["intent"], part))
                    self.assert_blocked(self.confirm, controller, answer["intent"], part)
                row = self.latest()
                self.assertEqual((row["state"], row["observed_effect"]["value"]), ("verified-unapplied", None))
                self.assertTrue(row["evidence"]["authoritative"])
                self.assert_consistent()

    def test_read_back_grant_that_does_not_count_settles_nothing(self) -> None:
        answer = self.request("lost_reply")
        merged = self.world.land()
        grants = {"missing": None, "expired": self.grant("read-back", expires_at=stamp(START)),
                  "revoked": self.grant("read-back", revoked=True), "for a submission": self.grant(),
                  "for another target": self.grant("read-back", target=f"{REPOSITORY}#2:dev"),
                  "for another project": self.grant("read-back", project_id="other"),
                  "for another policy": self.grant("read-back", policy_generation=POLICY + 1)}
        expected = {"reason": "effect_unknown", "next_action": "obtain_read_back_grant",
                    "key": answer["operation_key"]}
        for name, grant in grants.items():
            part = self.part(grant=grant)
            with self.subTest(grant=name):
                self.world.publish(merged.merge_commit)
                with self.session() as controller:
                    self.assert_stopped(self.read_back, controller, merged, part, **expected)
                with self.session(recovering=True) as controller:
                    self.assert_stopped(controller.reconcile_recovered, merged, self.world.tip, recovery=part,
                                        **expected)
                self.world.publish(self.world.start)
                with self.session() as controller:
                    self.assert_stopped(self.confirm, controller, answer["intent"], part, **expected)

    def test_read_back_grant_counts_until_it_ends(self) -> None:
        grant = self.grant("read-back")
        for _ in range(2):
            intent = self.request("refused")["intent"]
            with self.session() as controller:
                self.confirm(controller, intent, self.part(grant=grant))
        self.assertEqual(self.states(), ["verified-unapplied"] * 2)

    def test_observation_that_proves_nothing_keeps_the_operation_open(self) -> None:
        answer = self.request("lost_reply")
        merged = self.world.land()
        wrong = {"still open": self.world.pull, "another number": replace(merged, number=2),
                 "another head": replace(merged, head=OID), "no merge time": replace(merged, merged_at=None),
                 "another commit": replace(merged, merge_commit=self.world.start)}
        with self.session() as controller:
            for name, observed in wrong.items():
                with self.subTest(observation=name):
                    self.assert_blocked(self.read_back, controller, observed, self.part("read-back"))
            self.assert_blocked(controller.confirm_unapplied, answer["intent"], self.world.pull, self.world.tip,
                                "timeout", recovery=self.part("read-back"))
        self.assertEqual(self.states(), ["uncertain"])

    def test_effect_without_a_recovery_record_is_not_settled_with_the_part(self) -> None:
        with self.session() as controller:
            intent = self.begin(controller)["intent"]
            self.assert_blocked(self.confirm, controller, intent, self.part("read-back"))
            merged = self.world.land()
            self.assert_blocked(self.read_back, controller, merged, self.part("read-back"))
            self.read_back(controller, merged)
        self.assertNotIn("recovery_operations", self.world.record())

    def test_clock_behind_the_saved_step_settles_nothing_until_it_has_passed(self) -> None:
        self.request("lost_reply")
        merged, now = self.world.land(), self.clock.now
        self.clock.now = START.timestamp()
        with self.session() as controller:
            self.assert_blocked(self.read_back, controller, merged)
            self.clock.now = now
            self.read_back(controller, merged)
        self.assertEqual(self.states(), ["applied"])

    def test_merge_on_a_later_tip_is_settled_with_the_original_payload(self) -> None:
        answer = self.request("lost_reply")
        self.world.advance()
        merged = self.world.land()
        with self.session() as controller:
            self.assertEqual(self.read_back(controller, merged, self.part("read-back")), merged.merge_commit)
        self.assert_applied(answer)
        self.assertEqual(self.latest()["operation"]["payload_digest"], payload_digest(answer["intent"]))

    def interrupted_read_back(self, merged: Pull, point: tuple[int, str]) -> bool:
        """Read back in a session that ends around one write, and tell whether it got that far."""
        writes = Writes(self.world.path, point)
        with mock.patch.object(delivery_state, "replace_durably", writes), self.session() as controller:
            with contextlib.suppress(Crash, Blocked):
                self.read_back(controller, merged, self.part("read-back"))
        self.assert_consistent()
        return writes.count >= point[0]

    def test_interrupted_settlement_is_completed_by_the_next_read_back(self) -> None:
        for moved, writes in ((False, 1), (True, 2)):
            for number in range(1, writes + 1):
                with self.subTest(base_moved=moved, write=number):
                    self.world.reset()
                    self.request("lost_reply")
                    if moved:
                        self.world.advance()
                    merged, submissions = self.world.land(), len(self.receiver.submissions)
                    self.assertTrue(self.interrupted_read_back(merged, (number, "before")))
                    self.interrupted_read_back(merged, (1, "after"))
                    with self.session() as controller, contextlib.suppress(Blocked):
                        self.read_back(controller, merged, self.part("read-back"))
                    self.assertEqual((self.world.record()["stage"], self.states()),
                                     ("finalization", ["applied"]))
                    self.assertEqual(len(self.receiver.submissions), submissions)

    def test_external_integration_settles_the_pending_operation(self) -> None:
        def recover(controller: Any, observed: Pull, **options: Any) -> Json:
            return controller.recover_record({
                "observations": [asdict(observed)], "live_tip": self.world.tip, **options,
                "authorization": {"action": "recover", "record": self.world.binding.key,
                                  "record_digest": record_digest(self.world.record())}})

        for part in (MISSING, self.part("read-back")):
            with self.subTest(with_the_part=part is not MISSING):
                self.world.reset()
                answer = self.request("lost_reply")
                merged = self.world.land()
                with self.session(recovering=True) as controller:
                    self.assert_stopped(recover, controller, merged, recovery=self.part(grant=None),
                                        reason="effect_unknown", key=answer["operation_key"])
                    self.assertEqual(recover(controller, merged, **self.options(part))["status"], "integrated")
                self.assert_applied(answer)
                self.assertEqual(self.world.record()["stage"], "finalization")

    def test_returned_merge_leaves_the_repair_ledger_and_its_last_slot(self) -> None:
        ai = self.world.binding.root / ".ai"
        ledger = ai / "tasks/todo/task-change/repairs/outcomes/episode.json"
        ledger.parent.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, ledger.parents[1])
        ledger.write_text('{"used": 1, "limit": 2}\n', encoding="utf-8")

        def files() -> dict[str, tuple[bytes, int]]:
            return {str(path): (path.read_bytes(), path.stat().st_mtime_ns)
                    for path in ai.rglob("*") if path.is_file()}

        before = files()
        self.request("lost_reply")
        merged = self.world.land()
        with self.session() as controller:
            self.read_back(controller, merged, self.part("read-back"))
        self.assertEqual(files(), before)
        self.assertEqual(self.latest()["repair_budget"]["value"]["local"], {"used": 1, "limit": 2})
        self.assertEqual((self.states(), len(self.receiver.submissions)), (["applied"], 1))

    def test_uncertain_operation_blocks_abandonment(self) -> None:
        self.request("lost_reply")
        reason = "the evidence is gone"
        with self.session(recovering=True) as controller:
            proof = {"record_digest": record_digest(controller.lease.read()), "reason": reason}
            self.assert_blocked(controller.abandon_record, {
                "authorization": {"action": "abandon", "record": self.world.binding.key, **proof},
                "confirmation": {"action": "abandon", **proof}})

    def test_recovery_session_confirms_nonapplication_and_keeps_its_answer(self) -> None:
        for part in (MISSING, self.part("read-back")):
            with self.subTest(with_the_part=part is not MISSING):
                self.world.reset()
                self.request("refused")
                with self.session(recovering=True) as controller:
                    report = controller.reconcile_recovered(
                        self.world.pull, self.world.tip, outcome="transient-no-effect", **self.options(part))
                self.assertEqual((report["status"], report["replayed"]), ("unapplied", False))
                self.assertEqual(self.states(), ["verified-unapplied"])
                self.assert_consistent()


class StackSettlementTests(GuardCase):
    """A retarget and the merge after it are two requests with one target."""

    make_world = staticmethod(stack_world)

    def test_retarget_and_merge_are_settled_as_two_operations(self) -> None:
        first = self.request("lost_reply")
        retargeted = replace(self.world.pull, base="dev")
        with self.session() as controller:
            self.assertIsNone(self.read_back(controller, retargeted, self.part("read-back")))
            self.assert_consistent()
            used = self.latest()["grant"]["grant_id"]
            controller.publication_command(retargeted, self.world.tip)
            self.assert_stopped(self.begin, controller, self.part(grant=self.grant(grant_id=used)),
                                pull=retargeted, reason="grant_used", key=None)
            second = self.begin(controller, self.part(), pull=retargeted)
        self.assertEqual((first["action"], first["attempt"], second["action"], second["attempt"]),
                         ("retarget", 1, "merge", 1))
        merged = self.world.land()
        with self.session() as controller:
            self.read_back(controller, merged, self.part("read-back"))
        self.assertEqual(self.states(), ["applied", "applied"])
        self.assert_consistent()

    def test_ordinary_merge_after_a_settled_retarget_is_another_request(self) -> None:
        self.request()
        retargeted = replace(self.world.pull, base="dev")
        with self.session() as controller:
            self.read_back(controller, retargeted)
            self.assertEqual(self.begin(controller, pull=retargeted)["action"], "merge")
        self.assertEqual(self.states(), ["applied"])

    def test_interrupted_retarget_settlement_is_completed(self) -> None:
        retargeted = replace(self.world.pull, base="dev")
        for point in itertools.product((1, 2), ("before", "after")):
            with self.subTest(point=point):
                self.world.reset()
                self.request("lost_reply")
                with mock.patch.object(delivery_state, "replace_durably", Writes(self.world.path, point)):
                    with self.session() as controller, self.assertRaises(Crash):
                        self.read_back(controller, retargeted, self.part("read-back"))
                self.assert_consistent()
                with self.session() as controller, contextlib.suppress(Blocked):
                    self.read_back(controller, retargeted, self.part("read-back"))
                self.assertEqual(self.states(), ["applied"])
                self.assertEqual(self.world.record()["intent"]["retarget"]["base"], "dev")

    def test_external_integration_settles_a_pending_retarget(self) -> None:
        self.request("lost_reply")
        merged = self.world.land()
        with self.session(recovering=True) as controller:
            report = controller.reconcile_external_integration([merged], self.world.tip)
        self.assertEqual((report["status"], self.states()), ("integrated", ["applied"]))
        self.assert_consistent()


class ClosureSettlementTests(GuardCase):
    make_world = staticmethod(closure_world)

    def test_closure_merge_is_guarded_and_completes_the_delivery(self) -> None:
        self.unapplied()
        with self.session() as controller:
            self.assert_blocked(self.begin, controller)
        answer = self.request("lost_reply")
        self.assertEqual((answer["intent"]["stage"], answer["attempt"]), ("closure", 2))
        merged = self.world.land()
        with self.session() as controller:
            self.read_back(controller, merged, self.part("read-back"))
        self.assertEqual((self.world.record()["stage"], self.states()),
                         ("complete", ["verified-unapplied", "applied"]))
        self.assert_consistent()

    def test_closure_merge_on_a_later_tip_is_settled(self) -> None:
        self.request("lost_reply")
        self.world.advance()
        merged = self.world.land()
        with self.session() as controller:
            self.read_back(controller, merged)
        self.assertEqual((self.world.record()["stage"], self.states()), ("complete", ["applied"]))
        self.assert_consistent()

    def delivered(self, merged: Pull, guarded: bool) -> tuple[Any, ...]:
        """Refuse one request, merge with the next one and return everything the caller can see."""
        def part(operation: str) -> Any:
            return self.part(operation) if guarded else MISSING

        self.world.reset()
        with self.session() as controller:
            answers = [self.begin(controller, part("submit"))]
            self.confirm(controller, answers[0]["intent"], part("read-back"))
            blocked = controller.report("the provider refused the request")
            self.hold_lock(controller)
            answers.append(self.begin(controller, part("submit")))
            self.world.publish(merged.merge_commit)
            self.read_back(controller, merged, part("read-back"))
            complete = controller.report()
        record = self.world.record()
        self.assertEqual("recovery_operations" in record, guarded)
        record.pop("recovery_operations", None)
        shown = [{name: value for name, value in answer.items() if name not in ("operation_key", "attempt")}
                 for answer in answers]
        return shown, blocked, complete, record

    def test_record_and_report_are_equal_with_and_without_the_part(self) -> None:
        merged = self.world.land()
        ordinary, guarded = self.delivered(merged, False), self.delivered(merged, True)
        self.assertEqual(ordinary, guarded)
        self.assertEqual(guarded[2]["outcome"], "complete")


class RoomTests(GuardCase):
    """A request goes out only if the record can still take every write that settles it."""

    def send(self, limit: int) -> bool:
        """Send a guarded request with another size limit of the record, unless that is refused."""
        self.world.reset()
        with self.limited(limit), self.session() as controller:
            before = self.world.path.read_bytes()
            try:
                self.begin(controller, self.part())
            except Blocked as error:
                self.assertFalse(hasattr(error, "decision"))
                self.assertIn("room", str(error))
                self.assertEqual(self.world.path.read_bytes(), before)
                return False
        self.assertEqual(self.states(), ["uncertain"])
        return True

    @staticmethod
    def limited(limit: int) -> Any:
        return mock.patch.object(delivery_state, "RECORD_LIMIT", limit)

    def border(self) -> int:
        """Return the smallest limit with which the request goes out."""
        refused, sent = len(self.world.saved), len(self.world.saved) + 1024 * 1024
        self.assertTrue(self.send(sent))
        while sent - refused > 1:
            middle = (sent + refused) // 2
            refused, sent = (refused, middle) if self.send(middle) else (middle, sent)
        self.assertFalse(self.send(sent - 1))
        return sent

    def assert_settled_at_the_border(self, world: Callable[[], World],
                                     ways: dict[str, tuple[bool, Callable[[Pull], Any]]]) -> None:
        """Send at the border and settle in each way, with the limit that was just enough."""
        self.world = world()
        limit = self.border()
        for name, (moved, settle) in ways.items():
            with self.subTest(world=world.__name__, way=name):
                self.assertTrue(self.send(limit))
                if moved:
                    self.world.advance()
                with self.limited(limit):
                    settle(self.world.pull)
                self.assertNotIn(self.states()[-1], OPEN)
                self.assertEqual(self.world.record()["pending_provider_effects"], {})
                self.assert_consistent()

    def read(self, part: bool) -> Callable[[Pull], Any]:
        def settle(pull: Pull) -> None:
            observed = replace(pull, base="dev") if pull.base != "dev" else self.world.land()
            with self.session() as controller:
                self.read_back(controller, observed, self.part("read-back") if part else MISSING)
        return settle

    def refuse(self, part: bool) -> Callable[[Pull], Any]:
        def settle(pull: Pull) -> None:
            intent, = self.world.record()["pending_provider_effects"].values()
            with self.session() as controller:
                self.confirm(controller, intent, self.part("read-back") if part else MISSING, retry_after=600)
        return settle

    def recover(self, pull: Pull) -> None:
        merged = self.world.land()
        with self.session(recovering=True) as controller:
            self.assertEqual(controller.reconcile_recovered(merged, self.world.tip)["status"], "resolved")

    def integrate(self, pull: Pull) -> None:
        merged = [self.world.land()]
        if self.world is pair_world():
            following = replace(self.world.delivery.pulls[1], base="dev")
            merged.append(self.world.fixture.land(following))
            self.world.tip = self.world.fixture.live()
        with self.session(recovering=True) as controller:
            report = controller.reconcile_external_integration(merged, self.world.tip)
        self.assertEqual(report["status"], "integrated")

    def test_merge_at_the_border_is_settled_in_every_way(self) -> None:
        self.assert_settled_at_the_border(merge_world, {
            "read-back": (False, self.read(False)), "read-back with the part": (False, self.read(True)),
            "merge on a later tip": (True, self.read(True)), "nonapplication": (False, self.refuse(False)),
            "nonapplication with the part": (False, self.refuse(True)), "recovery": (False, self.recover),
            "external integration": (False, self.integrate)})

    def test_retarget_at_the_border_is_settled_in_every_way(self) -> None:
        self.assert_settled_at_the_border(stack_world, {
            "read-back": (False, self.read(True)), "nonapplication": (False, self.refuse(True)),
            "external integration": (False, self.integrate)})

    def test_closure_and_two_integrations_at_the_border_are_settled(self) -> None:
        self.assert_settled_at_the_border(closure_world, {
            "read-back": (False, self.read(True)), "merge on a later tip": (True, self.read(True)),
            "nonapplication": (False, self.refuse(True))})
        self.assert_settled_at_the_border(pair_world, {"external integration of both": (False, self.integrate)})

    def test_full_record_refuses_the_request_at_the_real_limit(self) -> None:
        record = self.world.record()
        self.request()
        sent = len(self.world.path.read_bytes())
        self.receiver = FakeReceiver(self.clock)
        # The writes of the request itself fit, and hardly anything after them does.
        filler = delivery_state.RECORD_LIMIT - sent - len('"delegation": "", ') - 16
        self.world.path.write_text(
            json.dumps({**record, "delegation": "x" * filler}, sort_keys=True) + "\n", encoding="utf-8")
        with self.session() as controller:
            self.assertIn("room", str(self.assert_blocked(self.begin, controller, self.part())))

    def test_report_beside_an_open_request_leaves_the_room(self) -> None:
        limit = self.border()
        self.assertTrue(self.send(limit))
        with self.limited(limit), self.session() as controller:
            self.assertIn("room", str(self.assert_blocked(controller.report, "the outcome is unknown")))
        merged = self.world.land()
        with self.limited(limit), self.session() as controller:
            self.read_back(controller, merged)
        self.assertEqual(self.states(), ["applied"])

    def test_ordinary_request_keeps_the_present_limit(self) -> None:
        with self.session() as controller:
            self.begin(controller)
        size = len(self.world.path.read_bytes())
        for limit in (size, size - 1):
            self.world.reset()
            with self.subTest(limit=limit), self.limited(limit), self.session() as controller:
                if limit == size:
                    self.begin(controller)
                else:
                    self.assertEqual(str(self.assert_blocked(self.begin, controller)),
                                     "delivery record exceeds byte limit")

    def test_ordinary_request_beside_a_settled_operation_needs_no_room(self) -> None:
        self.world = stack_world()
        self.world.reset()
        self.request()
        retargeted = replace(self.world.pull, base="dev")
        with self.session() as controller:
            self.read_back(controller, retargeted)
        settled = self.world.path.read_bytes()
        with self.session() as controller:
            self.begin(controller, pull=retargeted)
        size = len(self.world.path.read_bytes())
        self.world.path.write_bytes(settled)
        with self.limited(size), self.session() as controller:
            self.assertEqual(self.begin(controller, pull=retargeted)["action"], "merge")


# Calls that do not use the part

class OrdinaryGuardTests(GuardCase):
    """Leaving the part out never gets past a saved operation."""

    def test_unapplied_operation_refuses_an_ordinary_request_and_its_preview(self) -> None:
        key = self.unapplied()["operation_key"]
        for _ in range(2):
            with self.session() as controller:
                self.assertIn(key, str(self.assert_blocked(self.begin, controller)))
                self.assertIn(key, str(self.assert_blocked(
                    controller.publication_command, self.world.pull, self.world.tip)))

    def test_open_operation_whose_effect_was_cleared_elsewhere_refuses_every_request(self) -> None:
        self.request("lost_reply")
        self.world.write({**self.world.record(), "pending_provider_effects": {}})
        with self.session() as controller:
            self.assert_blocked(self.begin, controller)
            self.assert_blocked(controller.publication_command, self.world.pull, self.world.tip)
            self.assert_stopped(self.begin, controller, self.part(), reason="effect_unknown")

    def test_empty_container_is_no_operation(self) -> None:
        self.world.write({**self.world.record(), "recovery_operations": {}})
        with self.session() as controller:
            controller.publication_command(self.world.pull, self.world.tip)
            self.begin(controller)

    def test_damaged_or_contradictory_operations_refuse_every_request(self) -> None:
        self.unapplied()
        self.unapplied()
        saved = self.world.record()
        rows = saved["recovery_operations"]
        first, second = sorted(rows, key=lambda key: rows[key]["prepared_at"])

        def renamed(name: str, value: str) -> Json:
            """Change the identity of the second attempt and file the record under its new key."""
            row = replaced(rows[second], ("identity", name), value)
            return {first: rows[first], recovery_decision.operation_key(row["identity"]): row}

        operation = rows[first]["identity"]["operation_id"]
        damaged: dict[str, Any] = {
            "a list": list(rows.values()), "null": None, "text": "rows",
            "a row without content": {**rows, first: None},
            "another version": replaced(rows, (first, "schema_version"), 2),
            "a further field": replaced(rows, (second, "note"), "text"),
            "another key": {first: rows[first], "0" * 64: rows[second]},
            "a missing first attempt": {second: rows[second]},
            "an open earlier attempt": {**rows, first: {**rows[first], "state": "uncertain", "evidence": None}},
            "an attempt of another delivery": renamed("assignment_id", "other"),
            "an attempt of another role": renamed("role", "worker"),
            "another earlier attempt": replaced(rows, (second, "lineage"), "0" * 64),
            "two records of one attempt": {**rows, **renamed("task_id", "other")},
            "an attempt without a number": renamed("attempt_id", operation),
            "an attempt with a padded number": renamed("attempt_id", f"{operation}.02"),
            "another target": replaced(replaced(rows, (second, "operation", "target"), "other"),
                                       (second, "evidence", "target"), "other")}
        for name, value in damaged.items():
            with self.subTest(operations=name):
                self.world.write({**saved, "recovery_operations": value})
                with self.session() as controller:
                    self.assert_blocked(self.begin, controller)
                    self.assert_blocked(self.begin, controller, self.part())
                    self.assert_blocked(controller.publication_command, self.world.pull, self.world.tip)

    def test_unfit_record_of_a_pending_effect_is_not_settled(self) -> None:
        self.request("lost_reply")
        merged, saved, row = self.world.land(), self.world.record(), self.latest()
        key, = saved["recovery_operations"]
        later = stamp(START + timedelta(minutes=1))
        evidence = {"source": "test", "reference": "observations/1", "digest": digest("observation"),
                    "authoritative": True, "observed_at": later,
                    **{name: row["operation"][name] for name in ("target", "payload_digest", "external_reference")}}
        settled = recovery_decision.transition(row, 2, "verified-unapplied", evidence, later)
        self.clock.advance(120)
        other = replaced(row, ("operation", "payload_digest"), digest("another plan"))
        for name, value in (("another version", {**row, "schema_version": 2}), ("settled", settled),
                            ("another payload", other)):
            with self.subTest(record=name):
                self.world.write({**saved, "recovery_operations": {key: value}})
                with self.session() as controller:
                    self.assert_blocked(self.read_back, controller, merged)
                    self.assert_blocked(self.read_back, controller, merged, self.part("read-back"))

    def test_two_pending_effects_are_ambiguous(self) -> None:
        answer = self.request("lost_reply")
        merged, record = self.world.land(), self.world.record()
        other = {**answer["intent"], "action": "retarget"}
        record["pending_provider_effects"][payload_digest(other)] = other
        self.world.write(record)
        with self.session() as controller:
            self.assert_blocked(self.read_back, controller, merged, self.part("read-back"))
        with self.session(recovering=True) as controller, self.writes_nothing():
            report = controller.reconcile_recovered(merged, self.world.tip, recovery=self.part("read-back"))
        self.assertEqual(report["status"], "blocked")


# Later modules

class PairSettlementTests(GuardCase):
    make_world = staticmethod(pair_world)

    def test_external_integration_of_two_settles_the_one_pending_effect(self) -> None:
        for part in (MISSING, self.part("read-back")):
            with self.subTest(with_the_part=part is not MISSING):
                self.world.reset()
                answer = self.request("lost_reply")
                merged = [self.world.land()]
                merged.append(self.world.fixture.land(replace(self.world.delivery.pulls[1], base="dev")))
                self.world.tip = self.world.fixture.live()
                with self.session(recovering=True) as controller:
                    report = controller.reconcile_external_integration(merged, self.world.tip, **self.options(part))
                self.assertEqual((report["status"], self.world.record()["stage"], self.states()),
                                 ("integrated", "finalization", ["applied"]))
                self.assertEqual(list(self.operations()), [answer["operation_key"]])
                self.assertEqual(self.latest()["evidence"]["reference"], f"{REPOSITORY}#1")
                self.assert_consistent()


class LaterModuleTests(GuardCase):
    """Another module saves a push or creation with the same record, lease and guard."""

    make_world = staticmethod(draft_world)

    def intent(self, action: str = "create", **changes: Any) -> Json:
        target = "feature/x" if action == "push" else "dev"
        return intent_of(action, **{"stage": "draft", "target": target, "original_base": "dev", **changes})

    def time(self) -> str:
        return stamp(datetime.fromtimestamp(self.clock(), timezone.utc))

    def prepared(self, controller: Any, intent: Json, ordinal: int = 1) -> Json:
        identity, part = controller.request_identity(intent), self.part(grant=None)
        kept = ("snapshot", "policy_generation", "artifact", "obligations", "repair_budget", "review",
                "cost_reference", "measurements")
        return recovery_decision.prepare({
            **{name: part[name] for name in kept},
            "identity": {"project_id": PROJECT, "task_id": TASK, "assignment_id": self.world.binding.key,
                         "role": "provider", "attempt_id": f"{identity['operation_id']}.{ordinal}",
                         "operation_id": identity["operation_id"]},
            "operation": {"type": "provider", "target": identity["target"],
                          "payload_digest": payload_digest(intent),
                          "external_reference": known(identity["external_reference"])},
            "grant": {"grant_id": f"permit-{next(self.numbers)}", "expires_at": stamp(START + timedelta(hours=1)),
                      "authority": {"reference": "approvals/1", "digest": digest("approval")}},
            "expected_effect": known(digest("effect")),
            "pin": known({"digest": canonical_digest(self.pin), "release": "release-1"}),
            "lineage": None, "reason": None, "prepared_at": self.time()})

    def uncertain(self, row: Json) -> Json:
        return recovery_decision.transition(row, 1, "uncertain", None, self.time())

    def settled(self, row: Json, state: str, reference: str) -> Json:
        now = self.time()
        evidence = {"source": "provider observation", "reference": reference, "digest": digest(reference),
                    "authoritative": True, "observed_at": now,
                    **{name: row["operation"][name] for name in ("target", "payload_digest", "external_reference")}}
        return recovery_decision.transition(row, row["revision"], state, evidence, now)

    def carry_out(self, controller: Any, intent: Json, state: str, reference: str) -> None:
        """Save, send and settle one request in the recorded order."""
        prepared = self.prepared(controller, intent)
        uncertain = self.uncertain(prepared)
        settled = self.settled(uncertain, state, reference)
        for row, pending in ((prepared, True), (uncertain, True), (settled, False)):
            controller.lease.provider_pending(intent, pending, recovery=[row])
            self.assertEqual(self.latest(), row)
            self.assert_consistent()

    def test_creation_keeps_its_identity_after_the_number_is_known(self) -> None:
        intent = self.intent()
        with self.session() as controller:
            before = controller.request_identity(intent)
            self.carry_out(controller, intent, "applied", f"{REPOSITORY}#31")
        with self.session() as controller:
            row, = controller.recovery_attempts(intent)
            self.assertEqual(controller.request_identity(intent), before)
            self.assertEqual((row["identity"]["operation_id"], row["operation"]["target"],
                              row["operation"]["external_reference"]),
                             (before["operation_id"], before["target"], known(before["external_reference"])))
            self.assertEqual(row["evidence"]["reference"], f"{REPOSITORY}#31")
            self.assertEqual(json.dumps(self.world.record()).count("#31"), 1)
            merge = self.intent("merge", number=31)
            self.assertEqual(controller.recovery_attempts(merge), [])
            self.assertNotEqual(controller.request_identity(merge)["operation_id"], before["operation_id"])
            grant = self.grant(target=f"{REPOSITORY}#31:dev")
            self.assertTrue(controller.authorize_attempt(merge, self.part(grant=grant))["submission_allowed"])

    def test_push_and_creation_with_one_head_are_two_operations(self) -> None:
        push, creation = self.intent("push"), self.intent()
        with self.session() as controller:
            self.carry_out(controller, push, "applied", f"{REPOSITORY}@feature/x")
            self.assertEqual(controller.recovery_attempts(creation), [])
            self.carry_out(controller, creation, "applied", f"{REPOSITORY}#31")
            self.assertEqual([len(controller.recovery_attempts(intent)) for intent in (push, creation)], [1, 1])
        self.assertEqual(self.states(), ["applied", "applied"])

    def test_grant_counts_only_for_the_target_form_of_its_request(self) -> None:
        targets = {"push": f"{REPOSITORY}@feature/x:feature/x", "create": f"{REPOSITORY}@feature/x:dev",
                   "merge": f"{REPOSITORY}#31:dev"}
        with self.session() as controller:
            for (action, own), (other, target) in itertools.product(targets.items(), targets.items()):
                with self.subTest(request=action, grant=other):
                    intent = self.intent(action, number=31 if action == "merge" else None)
                    decision = controller.authorize_attempt(intent, self.part(grant=self.grant(target=target)))
                    self.assertEqual((decision["submission_allowed"], decision["reason"]),
                                     (True, "first_attempt") if own == target else (False, "grant_mismatch"))

    def test_attempts_of_a_creation_need_nonapplication_and_end_at_three(self) -> None:
        intent = self.intent()

        def authorized(controller: Any) -> Json:
            grant = self.grant(target=f"{REPOSITORY}@feature/x:dev")
            return controller.authorize_attempt(intent, self.part(grant=grant))

        for ordinal in range(1, 4):
            with self.session() as controller:
                self.assertTrue(authorized(controller)["submission_allowed"])
                row = self.prepared(controller, intent, ordinal)
                controller.lease.provider_pending(intent, True, recovery=[row])
                stopped = authorized(controller)
                self.assertEqual((stopped["reason"], stopped["operation_key"]),
                                 ("effect_unknown", recovery_decision.operation_key(row["identity"])))
                controller.lease.provider_pending(intent, False, recovery=[
                    self.settled(row, "verified-unapplied", f"{REPOSITORY}@feature/x")])
        with self.session() as controller:
            self.assertEqual(authorized(controller)["reason"], "attempt_limit")

    def test_second_pending_effect_is_refused_also_with_its_record(self) -> None:
        push, creation = self.intent("push"), self.intent()
        with self.session() as controller:
            controller.lease.provider_pending(push, True, recovery=[self.prepared(controller, push)])
            row = self.prepared(controller, creation)
            self.assert_blocked(controller.lease.provider_pending, creation, True, recovery=[row])
        self.assertEqual(self.states(), ["prepared"])

    def test_ordinary_settlement_refuses_push_and_creation(self) -> None:
        pull = Pull(REPOSITORY, 31, "dev", "feature/x", OID, "open", False)
        with self.session() as controller:
            for action in ("push", "create"):
                intent = self.intent(action)
                row = self.prepared(controller, intent)
                controller.lease.provider_pending(intent, True, recovery=[row])
                self.assert_blocked(controller.confirm_unapplied, intent, pull, self.world.tip,
                                    "transient-no-effect")
                self.assert_blocked(controller.reconcile_publication, pull, self.world.tip)
                controller.lease.provider_pending(intent, False, recovery=[
                    self.settled(row, "verified-unapplied", f"{REPOSITORY}@feature/x")])

    def test_lease_refuses_records_that_do_not_fit_and_writes_nothing(self) -> None:
        intent = self.intent()
        with self.session() as controller:
            lease, row = controller.lease, self.prepared(controller, intent)
            foreign = self.prepared(controller, self.intent(branch="feature/y"))
            nameless = {key: value for key, value in row.items() if key != "identity"}
            wrong: dict[str, Any] = {
                "an object": {"key": row}, "text": "row", "a list of texts": ["row"], "a list of null": [None],
                "a record without identity": [nameless], "a record of another request": [foreign],
                "one record twice": [row, row]}
            for name, value in wrong.items():
                with self.subTest(first_write=name):
                    self.assert_blocked(lease.provider_pending, intent, True, recovery=value)
            lease.provider_pending(intent, True, recovery=[row])
            current = self.uncertain(row)
            lease.provider_pending(intent, True, recovery=[current])
            for name, value in {
                    "an earlier revision": [row], "another request": [foreign], "no record": [],
                    "other content at one revision": [{**current, "reason": "changed"}],
                    "a skipped revision": [{**current, "revision": 4}]}.items():
                with self.subTest(second_write=name):
                    self.assert_blocked(lease.provider_pending, intent, True, recovery=value)
            self.assert_blocked(lease.provider_pending, intent, True)
            for name, value in {"text": "row", "a list of null": [None]}.items():
                with self.subTest(accept=name):
                    self.assert_blocked(lease.accept, "draft", {"evidence": "text"}, recovery=value)
            applied = self.settled(current, "applied", f"{REPOSITORY}#31")
            self.assert_blocked(lease.provider_pending, intent, True, recovery=[applied])
            self.assert_blocked(lease.provider_pending, intent, False, recovery=[current])
            self.assert_blocked(lease.accept, "draft", {"evidence": "text"}, recovery=[current])
            lease.accept("draft", {"evidence": "text"}, recovery=[applied])
        self.assertEqual((self.world.record()["stage"], self.operations()),
                         ("development", {recovery_decision.operation_key(row["identity"]): applied}))


class FurtherFieldTests(GuardCase):
    def test_field_of_another_module_stays_unchanged(self) -> None:
        field = {"state": "active", "rows": [1, {"text": "\u00fc"}]}
        self.world.write({**self.world.record(), "delegation": field})
        self.unapplied()
        self.replan()
        self.request("lost_reply")
        self.world.advance()
        merged = self.world.land()
        with self.session() as controller:
            self.read_back(controller, merged, self.part("read-back"))
            controller.report("the finalization is still open")
            shown = SESSION.dispatch(controller, {"action": "status"})
        self.assertEqual(self.world.record()["delegation"], field)
        self.assertEqual(self.states(), ["verified-unapplied", "applied"])
        self.assertEqual((shown["delegation"], shown["recovery_operations"]), (field, self.operations()))


# The session program

class SessionTests(GuardCase):
    def talk(self, controller: Any, *requests: Json) -> list[Json]:
        """Send requests through the loop of the session program and return its replies."""
        lines = "".join(json.dumps(request) + "\n" for request in requests)
        printed = io.StringIO()
        with mock.patch.object(sys, "stdin", SimpleNamespace(buffer=io.BytesIO(lines.encode()))):
            with contextlib.redirect_stdout(printed):
                SESSION.serve(controller, self.world.binding.root, controller.lease)
        return [json.loads(line) for line in printed.getvalue().splitlines()]

    def begin_request(self, **options: Any) -> Json:
        return {"action": "begin-publication", "pull": asdict(self.world.pull), "target_tip": self.world.tip,
                "policy": self.world.policy(), **options}

    def assert_refused_read_back(self, controller: Any, request: Json) -> None:
        with self.writes_nothing():
            reply, = self.talk(controller, {**request, "recovery": self.part(grant=None)})
        self.assertEqual((reply["ok"], reply.get("code")), (False, "effect_unknown"))

    def test_each_action_passes_the_part_on(self) -> None:
        with self.session() as controller:
            begun, = self.talk(controller, self.begin_request(recovery=self.part()))
            self.assertEqual((begun["ok"], begun["result"].get("attempt")), (True, 1), begun)
            confirm = {"action": "confirm-unapplied", "intent": begun["result"]["intent"],
                       "pull": asdict(self.world.pull), "target_tip": self.world.tip,
                       "provider_outcome": "transient-no-effect"}
            self.assert_refused_read_back(controller, confirm)
            replies = self.talk(controller, {**confirm, "recovery": self.part("read-back")},
                                {"action": "acquire-integration"}, self.begin_request(recovery=self.part()))
            self.assertEqual([reply["ok"] for reply in replies], [True] * 3, replies)
        merged = self.world.land()
        read = {"action": "reconcile-publication", "pull": asdict(merged), "target_tip": self.world.tip}
        with self.session() as controller:
            self.assert_refused_read_back(controller, read)
        recover = {"action": "recover", "observed": asdict(merged), "live_tip": self.world.tip,
                   "authorization": {"action": "recover", "record": self.world.binding.key,
                                     "record_digest": record_digest(self.world.record())}}
        with self.session(recovering=True) as controller:
            self.assert_refused_read_back(controller, recover)
        with self.session() as controller:
            settled, = self.talk(controller, {**read, "recovery": self.part("read-back")})
        self.assertEqual((settled["ok"], self.states()), (True, ["verified-unapplied", "applied"]))

    def test_stop_answers_with_error_code_and_decision(self) -> None:
        key = self.request("lost_reply").get("operation_key")
        with self.session() as controller, self.writes_nothing():
            reply, = self.talk(controller, self.begin_request(recovery=self.part(grant=self.grant(revoked=True))))
        self.assertEqual(reply.keys(), {"ok", "error", "code", "recovery"})
        self.assertEqual((reply["ok"], reply["code"], reply["recovery"]["operation_key"],
                          reply["recovery"]["next_action"]),
                         (False, "effect_unknown", key, "obtain_read_back_grant"))
        self.assertTrue(reply["error"])

    def test_guarded_request_beside_a_pending_effect_has_its_full_answer_under_a_testing_policy(self) -> None:
        key = self.request("lost_reply")["operation_key"]
        record = {**self.world.record(), "testing_policy": {"digest": digest("policy")}}
        self.world.write(record)
        grants = {"valid": self.grant(), "expired": self.grant(expires_at=stamp(START)), "missing": None}
        with self.session() as controller:
            for name, grant in grants.items():
                with self.subTest(grant=name), self.writes_nothing():
                    reply, = self.talk(controller, self.begin_request(recovery=self.part(grant=grant)))
                    self.assertEqual(reply.keys(), {"ok", "error", "code", "recovery"})
                    self.assertEqual((reply["ok"], reply["code"], reply["recovery"]["operation_key"],
                                      reply["recovery"]["submission_allowed"]), (False, "effect_unknown", key, False))

    def test_controller_refuses_every_pending_effect_that_the_gate_lets_through(self) -> None:
        intent = self.request("lost_reply")["intent"]
        saved = {**self.world.record(), "testing_policy": {"digest": digest("policy")}}
        effects, row = saved["pending_provider_effects"], self.latest()
        other = {**intent, "action": "retarget"}
        changes: dict[str, Json] = {
            "no recovery record": {"recovery_operations": {}},
            "two effects": {"pending_provider_effects": {**effects, payload_digest(other): other}},
            "another effect": {"pending_provider_effects": {payload_digest(other): other}},
            "a list of effects": {"pending_provider_effects": [intent]},
            "an unreadable effect": {"pending_provider_effects": {"key": None}},
            "an empty effect": {"pending_provider_effects": {"key": {}}},
            "unreadable operations": {"recovery_operations": [row]},
            "no operation row": {"recovery_operations": {"key": None}},
            "no intent": {"intent": None}, "another stage": {"stage": "finalization"}}
        for name, change in changes.items():
            self.world.write({**saved, **change})
            with self.subTest(record=name), self.session() as controller, self.writes_nothing():
                reply, = self.talk(controller, self.begin_request(recovery=self.part()))
                self.assertFalse(reply["ok"], reply)
                self.assertNotIn("result", reply)

    def test_testing_policy_keeps_its_answer_for_every_request_without_the_part(self) -> None:
        self.request("lost_reply")
        self.world.write({**self.world.record(), "testing_policy": {"digest": digest("policy")}})
        refused = [self.begin_request(), self.begin_request(recovery=None),
                   {"action": "replan-merge", "recovery": self.part()}, {"action": "acquire-integration"}]
        with self.session() as controller, self.writes_nothing():
            for request in refused:
                with self.subTest(action=request["action"], fields=sorted(request)):
                    reply, = self.talk(controller, request)
                    self.assertEqual(reply, {"ok": False, "error": "reconcile the pending provider effect first"})

    def test_malformed_part_is_an_invalid_request(self) -> None:
        with self.session() as controller, self.writes_nothing():
            for value in (None, "part", [], {}, 1, self.part(schema_version=2)):
                with self.subTest(part=str(value)[:20]):
                    reply, = self.talk(controller, self.begin_request(recovery=value))
                    self.assertEqual(reply, {"ok": False, "error": "invalid delivery session request"})

    def test_killed_program_leaves_a_request_that_only_read_back_settles(self) -> None:
        fixture, delivery = self.world.fixture, self.world.delivery
        for name, text in VERSIONS.items():
            path = self.runtime / name
            path.write_text(f"#!/bin/sh\necho {text}\n", encoding="utf-8")
            path.chmod(0o755)
        self.pin = self.new_pin(SCRIPTS / "delivery-session.py", SCRIPTS / "delivery_controller.py")
        now = datetime.now(timezone.utc)
        times = {"issued_at": stamp(now - timedelta(hours=1)), "expires_at": stamp(now + timedelta(hours=1))}

        first = fixture.session(delivery)
        self.addCleanup(first.kill)
        self.assertEqual(first.ask("acquire-integration"), {"acquired": True})
        answer = first.ask(**self.begin_request(recovery=self.part(grant=self.grant(**times))))
        self.receiver.fail_next("lost_reply")
        with self.assertRaises(NoReply):
            self.receiver.submit(answer)
        first.kill()

        second = fixture.session(delivery)
        self.addCleanup(second.kill)
        second.ask("acquire-integration")
        with self.writes_nothing():
            reply = second.send(**self.begin_request(recovery=self.part(grant=self.grant(**times))))
            self.assertEqual((reply["ok"], reply.get("code"), reply.get("recovery", {}).get("operation_key")),
                             (False, "effect_unknown", answer.get("operation_key")))
            self.assertFalse(second.send(**self.begin_request())["ok"])
        merged = self.world.land()
        second.ask("reconcile-publication", pull=asdict(merged), target_tip=self.world.tip,
                   recovery=self.part(grant=self.grant("read-back", **times)))
        self.assertEqual((self.states(), len(self.receiver.effects)), (["applied"], 1))
        self.assert_consistent()


# The receiver itself

class ReceiverTests(unittest.TestCase):
    def setUp(self) -> None:
        self.receiver = FakeReceiver(Clock())

    @staticmethod
    def guarded(key: str = "attempt-1", **changes: Any) -> Json:
        return {"intent": intent_of(**changes), "operation_key": key}

    def test_each_fault_counts_what_arrived_and_what_was_applied(self) -> None:
        expected = {"lost_reply": (NoReply, "applied"), "refused": (Refused, "refused"),
                    "timeout_applied": (NoReply, "applied"), "timeout_unapplied": (NoReply, "unapplied"),
                    "stop_before": (Stopped, None)}
        self.assertEqual(set(expected), set(FAULTS))
        for fault, (error, outcome) in expected.items():
            with self.subTest(fault=fault):
                receiver = FakeReceiver(Clock())
                receiver.fail_next(fault)
                with self.assertRaises(error):
                    receiver.submit(self.guarded())
                self.assertEqual([(row["effect_id"], row["outcome"]) for row in receiver.submissions],
                                 [] if outcome is None else [("attempt-1", outcome)])
                self.assertEqual([row["effect_id"] for row in receiver.effects],
                                 ["attempt-1"] if outcome == "applied" else [])
                self.assertEqual(receiver.submit(self.guarded("attempt-2")),
                                 {"effect_id": "attempt-2", "outcome": "applied"})

    def test_unknown_outcomes_look_the_same_to_the_caller(self) -> None:
        texts = set()
        for fault in ("lost_reply", "timeout_applied", "timeout_unapplied"):
            self.receiver.fail_next(fault)
            with self.assertRaises(NoReply) as caught:
                self.receiver.submit(self.guarded())
            texts.add(str(caught.exception))
        self.assertEqual(len(texts), 1)

    def test_repeated_request_and_new_plan_show_every_effect(self) -> None:
        moved = self.guarded("attempt-2", target_tip="d" * 40, tree="e" * 40)
        self.receiver.submit(self.guarded())
        self.receiver.submit(moved)
        submissions = copy.deepcopy(self.receiver.submissions)
        self.assertEqual(self.receiver.observe(moved)["effects"], ["attempt-1", "attempt-2"])
        self.assertEqual(self.receiver.observe(self.guarded(number=8))["state"], "absent")
        self.assertEqual(self.receiver.submissions, submissions)

    def test_ordinary_request_is_named_by_its_intent(self) -> None:
        reply = self.receiver.submit({"action": "merge", "intent": intent_of()})
        self.assertEqual(reply["effect_id"], canonical_digest(intent_of()))

    def test_malformed_request_and_unknown_fault_are_not_counted(self) -> None:
        for request in (None, {}, {"intent": {}}, {"intent": intent_of(), "operation_key": 1}):
            with self.subTest(request=str(request)[:20]), self.assertRaises(ValueError):
                self.receiver.submit(request)
        for fault in (None, "other", ["refused"]):
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                self.receiver.fail_next(fault)
        self.assertEqual((self.receiver.submissions, self.receiver.effects), ([], []))


if __name__ == "__main__":
    unittest.main()
