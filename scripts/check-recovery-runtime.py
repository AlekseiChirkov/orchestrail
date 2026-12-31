#!/usr/bin/env python3
"""Offline checks for the runtime pin and the measurement of the runtime that is really used."""
from __future__ import annotations

from collections.abc import Callable, Iterator
import contextlib
import copy
import gc
import hashlib
import importlib
import inspect
import itertools
import json
import os
from pathlib import Path
import select
import shutil
import signal
import sys
import tempfile
import threading
import time
from typing import Any
import unittest
from unittest import mock
import warnings

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import recovery_decision  # noqa: E402

MODULE = SCRIPTS / "recovery_runtime.py"
runtime: Any = importlib.import_module(MODULE.stem) if MODULE.exists() else None

Json = dict[str, Any]
Facts = list[tuple[str, str]]

NOW = "2026-01-31T10:00:00Z"
RELEASE = "release-1 \u00fc"
KINDS = {"helper": "helper", "rules": "rules", "profile": "profile", "tool": "tool",
         "harness": "harness"}
VERSIONS = {"tool": "tool 1.0", "harness": "harness 1.0"}
CHANGED = ("target_moved", "loaded_elsewhere", "bytes_changed", "version_changed", "target_missing")
UNKNOWN = ("unreadable", "unmeasured")
PIN_FIELDS = {"schema_version", "kind", "release", "created_at", "components"}
PINNED_FIELDS = {"component_id", "kind", "location", "resolved", "digest", "version"}
RESULT_FIELDS = {"schema_version", "kind", "state", "reason", "pin_digest", "release",
                 "components", "differences"}
ROW_FIELDS = {"component_id", "state", "resolved", "digest", "version"}
DIFFERENCE_FIELDS = {"component_id", "reason", "pinned", "effective"}


def known(value: Any) -> Json:
    return {"value": value, "reason": None}


def unknown(reason: str = "no answer") -> Json:
    return {"value": None, "reason": reason}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_digest(value: Any) -> str:
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(text.encode())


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
    """Return values that no field of any argument allows."""
    return {"nested": nested(100_000), "unprintable": Unprintable(), "generator": iter(()),
            "bytes": b"text", "boolean": True, "number key": {1: "a", "b": 2}}


def parts(value: Any) -> set[int]:
    """Return the identity of every object and list inside a JSON value."""
    if not isinstance(value, (dict, list)):
        return set()
    inner = value.values() if isinstance(value, dict) else value
    return {id(value)}.union(*map(parts, inner))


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


def contents(root: Path) -> dict[str, tuple[int, int, bytes]]:
    """Return mode, time of change and bytes of everything below a directory."""
    found = {}
    for path in sorted(root.rglob("*")):
        info = path.lstat()
        data = (os.fsencode(os.readlink(path)) if path.is_symlink()
                else path.read_bytes() if path.is_file() else b"")
        found[str(path.relative_to(root))] = (info.st_mode, info.st_mtime_ns, data)
    return found


def program(path: Path, body: str) -> Path:
    path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    path.chmod(0o755)
    return path


class OpenTrigger:
    """Runs an action once, directly before a file of a given name is opened.

    An audit hook sees every way to open a file and needs no knowledge of the module. It cannot be
    removed, so one shared hook stays installed and does nothing without an armed trigger.
    """

    armed: tuple[str, Callable[[], None]] | None = None
    installed = False

    @classmethod
    def arm(cls, name: str, action: Callable[[], None]) -> None:
        if not cls.installed:
            sys.addaudithook(cls._observe)
            cls.installed = True
        cls.armed = (name, action)

    @classmethod
    def _observe(cls, event: str, arguments: tuple[Any, ...]) -> None:
        if cls.armed is None or event != "open" or not isinstance(arguments[0], (str, bytes, Path)):
            return
        name, action = cls.armed
        if os.path.basename(os.fsdecode(arguments[0])) == name:
            cls.armed = None
            action()


class Probe:
    """Answers with recorded versions and keeps what it was asked."""

    def __init__(self) -> None:
        self.answers: dict[str, Any] = {name: known(text) for name, text in VERSIONS.items()}
        self.asked: list[Json] = []
        self.action: Callable[[str], None] = lambda component_id: None

    def __call__(self, component: Json) -> Any:
        self.asked.append(copy.deepcopy(component))
        self.action(component["component_id"])
        return self.answers[component["component_id"]]


class RuntimeCase(unittest.TestCase):
    """A small runtime whose five locations are links to the files of one release."""

    def setUp(self) -> None:
        if runtime is None:
            self.fail("scripts/recovery_runtime.py does not exist")
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.addCleanup(setattr, OpenTrigger, "armed", None)
        self.root = Path(temporary.name).resolve()
        self.release = self.root / "release"
        self.current = self.root / "current"
        self.current.mkdir()
        (self.release / "rules/nested").mkdir(parents=True)
        for name, text in (("helper", "helper"), ("profile", "profile"), ("tool", "tool"),
                           ("harness", "harness"), ("rules/first.md", "one"),
                           ("rules/nested/second.md", "two")):
            (self.release / name).write_text(text, encoding="utf-8")
        for name in KINDS:
            (self.current / name).symlink_to(self.release / name)
        self.probe = Probe()

    def components(self) -> list[Json]:
        return [{"component_id": name, "kind": kind, "location": str(self.current / name)}
                for name, kind in KINDS.items()]

    def create(self, components: Any = None, **changes: Any) -> Any:
        arguments = {"release": RELEASE, "now": NOW, "probe": self.probe, **changes}
        return runtime.create_pin(self.components() if components is None else components,
                                  **arguments)

    def loaded(self) -> Json:
        return {"helper": known(str(self.release / "helper"))}

    def repoint(self, name: str, target: Path | str) -> None:
        (self.current / name).unlink()
        (self.current / name).symlink_to(target)

    def copy_of(self, name: str) -> Path:
        """Return the same component with equal bytes at another place."""
        source, target = self.release / name, self.root / "copies" / name
        target.parent.mkdir(exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target, symlinks=True)
        else:
            shutil.copy2(source, target)
        return target

    def measure(self, pin: Any, loaded: Any = None) -> Json:
        """Measure and check what holds for every result, whatever was found."""
        loaded = self.loaded() if loaded is None else loaded
        before = copy.deepcopy((pin, loaded, self.probe.answers))
        result: Json = runtime.measure(pin, self.probe, loaded)
        self.assertEqual((pin, loaded, self.probe.answers), before)
        self.assertEqual(result.keys(), RESULT_FIELDS)
        self.assertEqual((result["schema_version"], result["kind"]), (1, "runtime_measurement"))
        for rows, fields in ((result["components"], ROW_FIELDS),
                             (result["differences"], DIFFERENCE_FIELDS)):
            self.assertTrue(all(row.keys() == fields for row in rows))
            names = [row["component_id"] for row in rows]
            self.assertEqual(names, sorted(names))
        supplied = parts(pin) | parts(loaded) | parts(self.probe.answers)
        self.assertFalse(parts(result) & supplied, "the result shares a part with its input")
        self.assert_accepted_by_the_decision(result)
        return result

    def assert_accepted_by_the_decision(self, result: Json) -> None:
        pinned = unknown() if result["pin_digest"] is None else known(result["pin_digest"])
        names = ("inputs", "dependencies", "requirements", "policy", "command", "environment")
        verdict = recovery_decision.decide({
            "schema_version": 1, "kind": "recovery_request", "project_id": "sample-project",
            "operation": {"type": "check", "target": "sample", "payload_digest": sha256(b"payload"),
                          "external_reference": unknown()},
            "record": None, "used_grant_ids": [],
            "snapshot": {**{name: known(sha256(name.encode())) for name in names},
                         "runtime": pinned},
            "policy_generation": known(1), "runtime": result, "receipt": None,
            "grants": {"submit": None, "read_back": None},
            "counters": {"launches": 0, "input_changes": 0, "attempts": 0}, "purpose": "ordinary",
            "remaining_reservation": unknown(), "new_risk": False, "now": NOW})
        expected = {"unchanged": ("rerun", "receipt_missing"),
                    "changed": ("stop", "runtime_changed"),
                    "unknown": ("stop", "runtime_unknown")}[result["state"]]
        self.assertEqual((verdict["decision"], verdict["reason"]), expected)

    def assert_found(self, result: Json, *expected: tuple[str, str]) -> None:
        """Expect exactly these differences and the states that follow from them."""
        self.assertEqual([(row["component_id"], row["reason"]) for row in result["differences"]],
                         list(expected))
        self.assertEqual(result["state"], state_of([reason for _, reason in expected]))
        for row in result["components"]:
            reasons = [reason for name, reason in expected if name == row["component_id"]]
            self.assertEqual(row["state"], state_of(reasons), row["component_id"])

    def assert_refused(self, call: Callable[[], object], code: str | None = None) -> None:
        """Expect a refusal, also of values that can neither be copied nor printed."""
        try:
            call()
        except ValueError as error:
            if code is not None:
                self.assertEqual(str(error), code)
            return
        except (RecursionError, TypeError, AttributeError, KeyError) as error:
            self.fail(f"{type(error).__name__} instead of a refusal")
        self.fail("the argument was accepted")


def state_of(reasons: list[str]) -> str:
    if any(reason in CHANGED for reason in reasons):
        return "changed"
    return "unknown" if reasons else "unchanged"


class PinTests(RuntimeCase):
    def test_pin_records_target_bytes_and_version_of_every_component(self) -> None:
        pin = self.create()

        self.assertEqual(pin.keys(), PIN_FIELDS)
        self.assertEqual((pin["schema_version"], pin["kind"], pin["release"], pin["created_at"]),
                         (1, "runtime_pin", RELEASE, NOW))
        rows = {row["component_id"]: row for row in pin["components"]}
        self.assertEqual(rows.keys(), KINDS.keys())
        for name, row in rows.items():
            with self.subTest(name):
                self.assertEqual(row.keys(), PINNED_FIELDS)
                self.assertEqual((row["kind"], row["location"]),
                                 (KINDS[name], str(self.current / name)))
                self.assertEqual(row["resolved"], known(str(self.release / name)))
                if name != "rules":
                    self.assertEqual(row["digest"], known(sha256(name.encode())))
                self.assertEqual(row["version"]["value"], VERSIONS.get(name))
                self.assertEqual(row["version"]["reason"] is None, name in VERSIONS)

    def test_pin_shares_no_part_with_its_input_and_changes_nothing(self) -> None:
        components, before = self.components(), contents(self.root)

        pin = self.create(components)

        self.assertEqual(components, self.components())
        self.assertFalse(parts(pin) & (parts(components) | parts(self.probe.answers)))
        self.assertEqual(contents(self.root), before)

    def test_order_of_the_components_does_not_change_the_pin(self) -> None:
        self.assertEqual(self.create(self.components()[::-1]), self.create())

    def test_only_tool_and_harness_are_probed_with_their_resolved_program(self) -> None:
        self.create()

        self.assertEqual({row["component_id"]: row["resolved"] for row in self.probe.asked},
                         {name: known(str(self.release / name)) for name in VERSIONS})

    def test_probe_cannot_change_the_pin_through_its_argument(self) -> None:
        expected = self.create()

        def careless(component: Json) -> Json:
            answer = known(VERSIONS[component["component_id"]])
            component["resolved"]["value"] = "/elsewhere"
            component.clear()
            return answer

        self.assertEqual(self.create(probe=careless), expected)

    def test_no_pin_without_every_kind(self) -> None:
        for missing in KINDS:
            with self.subTest(missing):
                rows = [row for row in self.components() if row["component_id"] != missing]
                self.assert_refused(lambda: self.create(rows))
        self.assert_refused(lambda: self.create([]))

    def test_two_components_of_one_kind_need_two_ids(self) -> None:
        second = {"component_id": "rules", "kind": "rules",
                  "location": str(self.current / "profile")}
        self.assert_refused(lambda: self.create([*self.components(), second]))

        pin = self.create([*self.components(), {**second, "component_id": "more-rules"}])

        self.assert_found(self.measure(pin))

    def test_no_pin_without_a_required_measurement(self) -> None:
        for name in ("helper", "rules", "profile", "tool"):
            with self.subTest(missing=name):
                self.repoint(name, self.root / "absent")
                self.assert_refused(self.create)
                self.repoint(name, name)
                self.assert_refused(self.create)
                self.repoint(name, self.release / name)
        for name in VERSIONS:
            with self.subTest(silent=name):
                self.probe.answers[name] = unknown()
                self.assert_refused(self.create)
                self.probe.answers[name] = known(VERSIONS[name])
        self.create()

    def test_malformed_argument_is_refused_without_reading_it(self) -> None:
        self.create()
        for case, value in malformed().items():
            for path in places(self.components()):
                with self.subTest(case, path=path):
                    components = replaced(self.components(), path, value)
                    self.assert_refused(lambda: self.create(components))
            for name in ("release", "now", "probe"):
                with self.subTest(case, argument=name):
                    self.assert_refused(lambda: self.create(**{name: value}))
        rows = self.components()
        self.assert_refused(lambda: self.create(row for row in rows))
        self.assert_refused(lambda: self.create(tuple(rows)))

    def test_wrong_value_of_an_argument_is_refused(self) -> None:
        for changes in ({"release": ""}, {"release": " "}, {"release": "a\nb"}, {"release": None},
                        {"release": "\ud800"}, {"now": None}, {"now": "2026-01-31"},
                        {"now": "2026-02-30T10:00:00Z"}, {"now": "2026-01-31T10:00:00+01:00"},
                        {"probe": None}):
            with self.subTest(ascii(changes)):
                self.assert_refused(lambda: self.create(**changes))
        for changes in ({"location": "relative/helper"}, {"location": ""}, {"kind": "library"},
                        {"component_id": ""}, {"component_id": None}, {"further": 1}):
            with self.subTest(changes):
                first, *others = self.components()
                self.assert_refused(lambda: self.create([{**first, **changes}, *others]))
        for name in ("component_id", "kind", "location"):
            with self.subTest(missing=name):
                rows = self.components()
                del rows[0][name]
                self.assert_refused(lambda: self.create(rows))


class DifferenceTests(RuntimeCase):
    def setUp(self) -> None:
        super().setUp()
        self.pin = self.create()
        self.probe.asked.clear()

    def test_equal_runtime_is_unchanged_and_names_its_pin(self) -> None:
        result = self.measure(self.pin)

        self.assert_found(result)
        self.assertEqual((result["pin_digest"], result["release"], result["reason"]),
                         (canonical_digest(self.pin), RELEASE, None))
        pinned = {row["component_id"]: row for row in self.pin["components"]}
        self.assertEqual({row["component_id"] for row in result["components"]}, pinned.keys())
        for row in result["components"]:
            for field in ("resolved", "digest", "version"):
                self.assertEqual(row[field]["value"], pinned[row["component_id"]][field]["value"])
        self.assertEqual(self.measure(self.pin), result)

    def test_equal_bytes_at_another_target_are_a_moved_target(self) -> None:
        for name in KINDS:
            with self.subTest(name):
                moved = self.copy_of(name)
                self.repoint(name, moved)

                result = self.measure(self.pin)

                self.assert_found(result, (name, "target_moved"))
                self.assertEqual(result["differences"][0]["pinned"], str(self.release / name))
                self.assertEqual(result["differences"][0]["effective"], str(moved))
                self.repoint(name, self.release / name)
        self.assert_found(self.measure(self.pin))

    def test_link_on_the_way_to_the_location_moves_the_target(self) -> None:
        shutil.copytree(self.release, self.root / "upgraded")
        (self.root / "active").symlink_to(self.release)
        rows = [{**row, "location": str(self.root / "active" / row["component_id"])}
                for row in self.components()]
        pin = self.create(rows)
        (self.root / "active").unlink()
        (self.root / "active").symlink_to(self.root / "upgraded")

        self.assert_found(self.measure(pin), *((name, "target_moved") for name in sorted(KINDS)))

    def test_one_changed_byte_is_found_in_every_file(self) -> None:
        for name in ("helper", "profile", "tool", "harness", "rules/first.md",
                     "rules/nested/second.md"):
            with self.subTest(name):
                path = self.release / name
                data, times = path.read_bytes(), path.stat()
                changed = bytes([data[0] ^ 1]) + data[1:]
                path.write_bytes(changed)
                os.utime(path, ns=(times.st_atime_ns, times.st_mtime_ns))

                result = self.measure(self.pin)

                component = name.split("/")[0]
                self.assert_found(result, (component, "bytes_changed"))
                difference, = result["differences"]
                pinned = {row["component_id"]: row["digest"]["value"]
                          for row in self.pin["components"]}
                self.assertEqual(difference["pinned"], pinned[component])
                if component != "rules":
                    self.assertEqual(difference["effective"], sha256(changed))
                self.assertNotEqual(difference["effective"], difference["pinned"])
                path.write_bytes(data)
        self.assert_found(self.measure(self.pin))

    def test_other_version_is_found_with_equal_bytes(self) -> None:
        for name, version in VERSIONS.items():
            for other in (f"{version}.1", version.upper(), "2"):
                with self.subTest(name, other=other):
                    self.probe.answers[name] = known(other)
                    result = self.measure(self.pin)
                    self.assert_found(result, (name, "version_changed"))
                    self.assertEqual(result["differences"], [{
                        "component_id": name, "reason": "version_changed", "pinned": version,
                        "effective": other}])
            self.probe.answers[name] = known(version)

    def test_helper_loaded_from_a_copy_is_found_with_an_unchanged_manifest(self) -> None:
        elsewhere = str(self.copy_of("helper"))

        result = self.measure(self.pin, {"helper": known(elsewhere)})

        self.assert_found(result, ("helper", "loaded_elsewhere"))
        self.assertEqual(result["differences"], [{
            "component_id": "helper", "reason": "loaded_elsewhere",
            "pinned": str(self.release / "helper"), "effective": elsewhere}])

    def test_loaded_path_counts_only_in_its_resolved_spelling(self) -> None:
        for path in (self.current / "helper", self.release / "rules/../helper"):
            with self.subTest(path.name):
                result = self.measure(self.pin, {"helper": known(str(path))})
                self.assert_found(result, ("helper", "loaded_elsewhere"))

    def test_helper_is_compared_with_the_pinned_and_not_with_the_present_target(self) -> None:
        moved = self.copy_of("helper")
        self.repoint("helper", moved)

        result = self.measure(self.pin, {"helper": known(str(moved))})

        self.assert_found(result, ("helper", "target_moved"), ("helper", "loaded_elsewhere"))

    def test_absent_file_is_a_proven_change(self) -> None:
        def dangle(name: str) -> None:
            self.repoint(name, self.root / "absent")

        def remove(name: str) -> None:
            (self.current / name).unlink()

        def obstruct(name: str) -> None:
            self.repoint(name, self.release / "helper/below")

        for name, lose in itertools.product(KINDS, (dangle, remove, obstruct)):
            with self.subTest(name, how=lose.__name__):
                lose(name)
                result = self.measure(self.pin)
                self.assert_found(result, (name, "target_missing"))
                difference, = result["differences"]
                self.assertEqual((difference["pinned"], difference["effective"]),
                                 (str(self.release / name), None))
                (self.current / name).unlink(missing_ok=True)
                (self.current / name).symlink_to(self.release / name)

    def test_target_that_cannot_be_read_is_unknown(self) -> None:
        os.mkfifo(self.root / "pipe")
        for name in KINDS:
            with self.subTest(name, loop=True):
                self.repoint(name, name)
                result = self.measure(self.pin)
                self.assert_found(result, (name, "unreadable"))
                self.assertIsNone(result["differences"][0]["effective"])
            with self.subTest(name, pipe=True):
                (self.release / name).rename(self.root / "aside")
                os.mkfifo(self.release / name)
                self.repoint(name, self.release / name)
                self.assert_found(self.measure(self.pin), (name, "unreadable"))
                (self.release / name).unlink()
                (self.root / "aside").rename(self.release / name)

    def test_file_above_the_size_limit_is_unreadable(self) -> None:
        longest = max(len(path.read_bytes()) for path in self.release.rglob("*") if path.is_file())
        self.assertGreaterEqual(runtime.MAXIMUM_FILE_BYTES, 512 * 1024 ** 2)
        with mock.patch.object(runtime, "MAXIMUM_FILE_BYTES", longest):
            self.assert_found(self.measure(self.pin))
            for name, file in (("helper", "helper"), ("rules", "rules/first.md")):
                with self.subTest(name):
                    path = self.release / file
                    data = path.read_bytes()
                    path.write_bytes(b"x" * (longest + 1))
                    self.assert_found(self.measure(self.pin), (name, "unreadable"))
                    path.write_bytes(data)

    @unittest.skipIf(os.geteuid() == 0, "permissions do not bind this user")
    def test_target_without_permission_is_unknown_and_never_missing(self) -> None:
        for name, protected in (("helper", "helper"), ("rules", "rules/first.md"),
                                ("rules", "rules/nested"), ("rules", "rules")):
            with self.subTest(protected):
                path = self.release / protected
                mode = path.stat().st_mode
                path.chmod(0)
                try:
                    self.assert_found(self.measure(self.pin), (name, "unreadable"))
                finally:
                    path.chmod(mode)
        self.release.chmod(0)
        try:
            result = self.measure(self.pin)
        finally:
            self.release.chmod(0o755)
        self.assert_found(result, *((name, "unreadable") for name in sorted(KINDS)))

    def test_missing_measurement_is_unknown_and_never_equal(self) -> None:
        for name, version in VERSIONS.items():
            with self.subTest(name):
                self.probe.answers[name] = unknown("time limit")
                result = self.measure(self.pin)
                self.assert_found(result, (name, "unmeasured"))
                self.assertEqual(result["differences"], [{
                    "component_id": name, "reason": "unmeasured", "pinned": version,
                    "effective": None}])
                self.probe.answers[name] = known(version)
        for loaded in ({}, {"helper": unknown("not reported")}):
            with self.subTest(loaded=loaded):
                result = self.measure(self.pin, loaded)
                self.assert_found(result, ("helper", "unmeasured"))
                self.assertEqual(result["differences"], [{
                    "component_id": "helper", "reason": "unmeasured",
                    "pinned": str(self.release / "helper"), "effective": None}])

    def test_every_helper_needs_its_own_loaded_path(self) -> None:
        second = {"component_id": "second-helper", "kind": "helper",
                  "location": str(self.current / "profile")}
        pin = self.create([*self.components(), second])
        both = {**self.loaded(), "second-helper": known(str(self.release / "profile"))}

        self.assert_found(self.measure(pin, both))
        self.assert_found(self.measure(pin), ("second-helper", "unmeasured"))
        self.assert_found(self.measure(pin, {**both, "second-helper": both["helper"]}),
                          ("second-helper", "loaded_elsewhere"))

    def test_change_beside_an_unknown_component_is_reported_with_it(self) -> None:
        self.probe.answers["tool"] = unknown()
        (self.release / "profile").write_text("other", encoding="utf-8")
        self.assert_found(self.measure(self.pin), ("profile", "bytes_changed"),
                          ("tool", "unmeasured"))

        moved = self.copy_of("tool")
        moved.write_text("other", encoding="utf-8")
        self.repoint("tool", moved)
        self.assert_found(self.measure(self.pin), ("profile", "bytes_changed"),
                          ("tool", "target_moved"), ("tool", "bytes_changed"),
                          ("tool", "unmeasured"))

    def test_probe_is_asked_for_the_present_program_and_not_for_the_pinned_one(self) -> None:
        moved = self.copy_of("tool")
        self.repoint("tool", moved)

        self.measure(self.pin)

        asked = {row["component_id"]: row for row in self.probe.asked}
        self.assertEqual(asked.keys(), VERSIONS.keys())
        self.assertEqual(asked["tool"]["resolved"], known(str(moved)))
        self.assertEqual((asked["tool"]["kind"], asked["tool"]["location"]),
                         ("tool", str(self.current / "tool")))

    def test_measurement_writes_nothing_for_any_state(self) -> None:
        for name, target in (("helper", self.release / "helper"),
                             ("helper", self.release / "profile"), ("helper", "helper")):
            self.repoint(name, target)
            before = contents(self.root)
            self.measure(self.pin)
            self.assertEqual(contents(self.root), before)

    def test_no_combination_with_a_missing_measurement_is_unchanged(self) -> None:
        helper, rules = self.release / "helper", self.release / "rules/link"
        copied = self.copy_of("helper")

        def restore() -> None:
            helper.write_text("helper", encoding="utf-8")
            self.repoint("helper", helper)

        files: dict[str, tuple[Callable[[], object], list[str]]] = {
            "same": (lambda: None, []),
            "bytes": (lambda: helper.write_text("HELPER", encoding="utf-8"), ["bytes_changed"]),
            "moved": (lambda: self.repoint("helper", copied), ["target_moved"]),
            "missing": (lambda: self.repoint("helper", "absent"), ["target_missing"]),
            "loop": (lambda: self.repoint("helper", "helper"), ["unreadable"])}
        trees: dict[str, tuple[Callable[[], object], list[str]]] = {
            "same": (lambda: None, []),
            "added": (lambda: rules.symlink_to("first.md"), ["bytes_changed"]),
            "leaving": (lambda: rules.symlink_to("../profile"), ["unreadable"])}
        paths = {"same": (self.loaded(), []),
                 "elsewhere": ({"helper": known(str(copied))}, ["loaded_elsewhere"]),
                 "silent": ({}, ["unmeasured"])}
        answers = {"same": [], "other": ["version_changed"], "silent": ["unmeasured"]}

        for (change, file), (grow, tree) in itertools.product(files.values(), trees.values()):
            change()
            grow()
            for (loaded, path), tool, harness in itertools.product(paths.values(), answers, answers):
                for name, answer in (("tool", tool), ("harness", harness)):
                    self.probe.answers[name] = {"same": known(VERSIONS[name]), "other": known("9"),
                                                "silent": unknown()}[answer]
                found = [("harness", reason) for reason in answers[harness]]
                found += [("helper", reason) for reason in sorted(file + path, key=(
                    CHANGED + UNKNOWN).index)]
                found += [("rules", reason) for reason in tree]
                found += [("tool", reason) for reason in answers[tool]]
                with self.subTest(found):
                    self.assert_found(self.measure(self.pin, loaded), *found)
            restore()
            rules.unlink(missing_ok=True)


class DirectoryTests(RuntimeCase):
    def assert_change(self, change: Callable[[Path], object], reason: str = "bytes_changed") -> None:
        rules = self.release / "rules"
        shutil.copytree(rules, self.root / "original", symlinks=True)
        pin = self.create()
        change(rules)
        try:
            self.assert_found(self.measure(pin), ("rules", reason))
        finally:
            shutil.rmtree(rules) if rules.is_dir() else rules.unlink()
            (self.root / "original").rename(rules)
        self.assert_found(self.measure(pin))

    def test_every_change_of_names_types_and_bytes_is_found(self) -> None:
        (self.release / "rules/link").symlink_to("nested/second.md")
        (self.release / "rules/empty").write_bytes(b"")
        changes: dict[str, Callable[[Path], object]] = {
            "added file": lambda rules: (rules / "nested/third.md").write_bytes(b""),
            "added directory": lambda rules: (rules / "nested/more").mkdir(),
            "added hidden file": lambda rules: (rules / ".hidden").write_bytes(b"x"),
            "removed file": lambda rules: (rules / "first.md").unlink(),
            "renamed file": lambda rules: (rules / "first.md").rename(rules / "final.md"),
            "moved file": lambda rules: (rules / "first.md").rename(rules / "nested/first.md"),
            "bytes moved to the next file": lambda rules: (
                (rules / "empty").write_bytes(b"one"), (rules / "first.md").write_bytes(b"")),
            "file instead of a link": lambda rules: (
                (rules / "link").unlink(), (rules / "link").write_bytes(b"two")),
            "file with the text of the link": lambda rules: (
                (rules / "link").unlink(),
                (rules / "link").write_bytes(b"nested/second.md")),
            "link instead of a file": lambda rules: (
                (rules / "empty").unlink(), (rules / "empty").symlink_to("first.md")),
            "link to another file": lambda rules: (
                (rules / "link").unlink(), (rules / "link").symlink_to("empty")),
            "directory instead of a file": lambda rules: (
                (rules / "empty").unlink(), (rules / "empty").mkdir()),
            "emptied": lambda rules: (shutil.rmtree(rules), rules.mkdir()),
            "file instead of the directory": lambda rules: (
                shutil.rmtree(rules), rules.write_bytes(b""))}
        for name, change in changes.items():
            with self.subTest(name):
                self.assert_change(change)

    def test_link_to_another_file_with_equal_bytes_is_found(self) -> None:
        rules = self.release / "rules"
        (rules / "copy.md").write_bytes((rules / "first.md").read_bytes())
        (rules / "link").symlink_to("first.md")

        def redirect(rules: Path) -> None:
            (rules / "link").unlink()
            (rules / "link").symlink_to("copy.md")

        self.assert_change(redirect)

    def test_link_that_leaves_the_directory_is_unreadable(self) -> None:
        outside = self.release / "rules-extra"
        outside.mkdir()
        (outside / "file").write_bytes(b"x")
        for number, target in enumerate(("../profile", "../rules-extra/file", "../rules-extra", "..",
                                         str(self.release / "profile"), "absent", "added")):
            with self.subTest(number):
                self.assert_change(lambda rules: (rules / "added").symlink_to(target), "unreadable")
        with self.subTest("below"):
            self.assert_change(
                lambda rules: (rules / "nested/added").symlink_to("../../profile"), "unreadable")

    def outside_links(self) -> dict[str, str]:
        """Return links that end in the directory but depend on a place outside of it."""
        rules = self.release / "rules"
        (rules / "nested/first.md").write_text("three", encoding="utf-8")
        (self.release / "side").mkdir()
        for name, target in (("file-hop", rules / "first.md"), ("hop", rules),
                             ("nested-hop", rules / "nested")):
            (self.root / name).symlink_to(target)
        (self.release / "rules-hop").symlink_to(rules)
        (rules / "alias").symlink_to("nested")
        return {"link outside": "../../file-hop", "link to a directory": "../../nested-hop",
                "link in the middle": "../../hop/first.md",
                "absolute link in the middle": str(self.root / "hop/first.md"),
                "absolute link outside": str(self.root / "file-hop"),
                "neighbour with a longer name": "../rules-hop/first.md",
                "place outside after a link inside": "alias/../../../hop/first.md",
                "directory outside": "../side/../rules/first.md"}

    def test_link_that_depends_on_a_place_outside_the_directory_allows_no_pin(self) -> None:
        link = self.release / "rules/link"
        for case, target in self.outside_links().items():
            with self.subTest(case):
                link.symlink_to(target)
                self.assertTrue(link.exists())
                try:
                    self.assert_refused(self.create)
                finally:
                    link.unlink()

    def test_link_that_depends_on_a_place_outside_the_directory_is_unreadable(self) -> None:
        for case, target in self.outside_links().items():
            with self.subTest(case):
                self.assert_change(lambda rules: (rules / "link").symlink_to(target), "unreadable")
        with self.subTest("behind a link inside"):
            self.assert_change(lambda rules: (
                (rules / "link").symlink_to("nested/other"),
                (rules / "nested/other").symlink_to("../../../hop/first.md")), "unreadable")

    def test_link_through_a_file_has_no_target(self) -> None:
        self.assert_change(
            lambda rules: (rules / "link").symlink_to("first.md/../nested/second.md"), "unreadable")

    def test_link_that_only_the_directory_decides_is_measured(self) -> None:
        rules = self.release / "rules"
        (rules / "alias").symlink_to("nested")
        for number, target in enumerate(("./first.md", "alias/second.md", "alias", ".", "nested/..",
                                         "../rules/first.md", str(rules / "first.md"))):
            with self.subTest(number):
                (rules / "link").symlink_to(target)
                self.assert_change(lambda rules: (rules / "first.md").write_bytes(b"ONE"))
                (rules / "link").unlink()

    def test_other_text_of_a_link_counts_with_the_same_target(self) -> None:
        (self.release / "rules/link").symlink_to("first.md")

        def respell(rules: Path) -> None:
            (rules / "link").unlink()
            (rules / "link").symlink_to("./first.md")

        self.assert_change(respell)

    def test_file_that_moves_into_the_directory_before_it_is_found(self) -> None:
        rules = self.release / "rules"
        (rules / "sub").mkdir()
        (rules / "t").write_text("moved", encoding="utf-8")

        self.assert_change(lambda rules: (rules / "t").rename(rules / "sub/t"))

    def test_directory_digest_covers_its_canonical_listing(self) -> None:
        (self.release / "rules/link").symlink_to("first.md")
        listing = ('{"entries":[["first.md","file","' + sha256(b"one") + '"],'
                   '["link","link","first.md"],["nested","directory",null],'
                   '["nested/second.md","file","' + sha256(b"two") + '"]],"kind":"directory"}')

        rows = {row["component_id"]: row for row in self.create()["components"]}

        self.assertEqual(rows["rules"]["digest"], known(sha256(listing.encode())))

    def test_chain_of_links_that_the_system_refuses_is_unreadable(self) -> None:
        chain = self.root / "chain"
        chain.mkdir()
        length = sys.getrecursionlimit() + 100
        for number in range(length):
            (chain / str(number)).symlink_to(str(number + 1))
        (chain / str(length)).write_text("helper", encoding="utf-8")
        pin = self.create()
        self.repoint("helper", chain / "0")

        self.assert_found(self.measure(pin), ("helper", "unreadable"))

        self.repoint("helper", self.release / "helper")
        self.repoint("rules", chain)
        self.assert_found(self.measure(pin), ("rules", "target_moved"), ("rules", "unreadable"))

    def test_pipe_in_the_directory_is_unreadable(self) -> None:
        self.assert_change(lambda rules: os.mkfifo(rules / "pipe"), "unreadable")

    def test_no_pin_for_a_directory_with_a_link_that_leaves_it(self) -> None:
        link = self.release / "rules/link"
        link.symlink_to("nested/second.md")
        self.create()
        link.unlink()
        link.symlink_to("../profile")

        self.assert_refused(self.create)

    def test_empty_directory_differs_from_an_empty_file(self) -> None:
        rules = self.release / "rules"
        shutil.rmtree(rules)
        rules.mkdir()
        pin = self.create()
        self.assert_found(self.measure(pin))
        rules.rmdir()
        rules.write_bytes(b"")

        self.assert_found(self.measure(pin), ("rules", "bytes_changed"))

    def test_time_and_order_of_creation_do_not_count(self) -> None:
        pin = self.create()
        rules = self.release / "rules"
        shutil.rmtree(rules)
        (rules / "nested").mkdir(parents=True)
        (rules / "nested/second.md").write_text("two", encoding="utf-8")
        (rules / "first.md").write_text("one", encoding="utf-8")
        os.utime(rules / "first.md", (1, 1))

        self.assert_found(self.measure(pin))


class ExchangeTests(RuntimeCase):
    """Files that change while they are measured."""

    def exchanges(self) -> dict[str, tuple[str, str, Callable[[], object]]]:
        """Return the component, the file that is about to be opened, and the change."""
        other = self.root / "other"
        other.write_text("other", encoding="utf-8")
        copied = self.copy_of("helper")
        rules = self.release / "rules"

        def link_in_place() -> None:
            (self.release / "helper").unlink()
            (self.release / "helper").symlink_to(copied)

        return {
            "location points elsewhere": ("helper", "helper", lambda: self.repoint("helper", other)),
            "location points to a copy": ("helper", "helper", lambda: self.repoint("helper", copied)),
            "target becomes a link": ("helper", "helper", link_in_place),
            "first file": ("rules", "second.md", lambda: (rules / "first.md").write_text("ONE")),
            "second file": ("rules", "first.md",
                            lambda: (rules / "nested/second.md").write_text("TWO")),
            "further file": ("rules", "second.md", lambda: (rules / "a.md").write_text("new")),
            "further file below": ("rules", "first.md",
                                   lambda: (rules / "nested/z.md").write_text("new"))}

    def test_file_that_changes_while_it_is_read_is_never_unchanged(self) -> None:
        for case in self.exchanges():
            with self.subTest(case):
                self.doCleanups()
                self.setUp()
                pin = self.create()
                component, name, change = self.exchanges()[case]
                OpenTrigger.arm(name, lambda: (change(), None)[1])

                result = self.measure(pin)

                self.assertIsNone(OpenTrigger.armed, "the file was never opened")
                self.assertNotEqual(result["state"], "unchanged")
                self.assertEqual({row["component_id"] for row in result["differences"]}, {component})

    def test_file_that_becomes_a_pipe_when_it_is_opened_is_unreadable(self) -> None:
        def give_up(number: int, frame: object) -> None:
            raise AssertionError("the measurement waits for the pipe")

        previous = signal.signal(signal.SIGALRM, give_up)
        self.addCleanup(signal.signal, signal.SIGALRM, previous)
        self.addCleanup(signal.alarm, 0)
        for component, name in (("helper", "helper"), ("rules", "rules/first.md")):
            with self.subTest(component):
                path = self.release / name
                pin = self.create()

                def exchange() -> None:
                    path.unlink()
                    os.mkfifo(path)

                OpenTrigger.arm(path.name, exchange)
                signal.alarm(5)
                result = self.measure(pin)
                signal.alarm(0)

                self.assertIsNone(OpenTrigger.armed, "the file was never opened")
                self.assert_found(result, (component, "unreadable"))
                path.unlink()
                path.write_text("present", encoding="utf-8")

    def test_pin_of_a_changing_file_is_refused_or_describes_the_present_file(self) -> None:
        for case in self.exchanges():
            with self.subTest(case):
                self.doCleanups()
                self.setUp()
                _, name, change = self.exchanges()[case]
                OpenTrigger.arm(name, lambda: (change(), None)[1])
                try:
                    pin = self.create()
                except ValueError:
                    pin = None
                self.assertIsNone(OpenTrigger.armed, "the file was never opened")
                if pin is not None:
                    present = {"helper": known(str((self.current / "helper").resolve()))}
                    self.assert_found(self.measure(pin, present))

    def test_change_during_a_probe_is_found(self) -> None:
        for probed, changed in itertools.product(VERSIONS, ("helper", "profile", "tool", "harness")):
            with self.subTest(probed, changed=changed):
                self.doCleanups()
                self.setUp()
                pin = self.create()

                def exchange(name: str) -> None:
                    if name == probed:
                        (self.release / changed).write_text("other", encoding="utf-8")

                self.probe.action = exchange
                self.assert_found(self.measure(pin), (changed, "bytes_changed"))

    def test_version_of_a_program_that_was_exchanged_after_the_probe_does_not_count(self) -> None:
        pin = self.create()
        copied = self.copy_of("tool")
        self.repoint("tool", copied)
        self.probe.action = lambda name: (
            self.repoint("tool", self.release / "tool") if name == "tool" else None)

        result = self.measure(pin)

        self.assertIn(known(str(copied)), [row["resolved"] for row in self.probe.asked])
        self.assertNotEqual(result["state"], "unchanged")
        self.assertEqual({row["component_id"] for row in result["differences"]}, {"tool"})


class RemoteHarnessTests(RuntimeCase):
    """A harness may have no local file. Then its version is the whole measurement."""

    def setUp(self) -> None:
        super().setUp()
        (self.current / "harness").unlink()
        self.pin = self.create()
        self.probe.asked.clear()

    def test_harness_without_a_file_is_pinned_and_measured_by_its_version(self) -> None:
        row, = (row for row in self.pin["components"] if row["component_id"] == "harness")
        self.assertIsNone(row["resolved"]["value"])
        self.assertIsNone(row["digest"]["value"])
        self.assertEqual(row["version"], known(VERSIONS["harness"]))

        self.assert_found(self.measure(self.pin))
        self.probe.answers["harness"] = known("harness 2.0")
        self.assert_found(self.measure(self.pin), ("harness", "version_changed"))
        self.probe.answers["harness"] = unknown()
        self.assert_found(self.measure(self.pin), ("harness", "unmeasured"))

    def test_harness_file_that_appears_later_is_a_change(self) -> None:
        (self.current / "harness").symlink_to(self.release / "harness")

        result = self.measure(self.pin)

        self.assert_found(result, ("harness", "target_moved"))
        self.assertEqual((result["differences"][0]["pinned"], result["differences"][0]["effective"]),
                         (None, str(self.release / "harness")))

    def test_harness_whose_file_cannot_be_read_is_never_unchanged(self) -> None:
        loop = self.current / "harness"
        loop.symlink_to("harness")
        self.assert_found(self.measure(self.pin), ("harness", "unreadable"))

        unread = self.create()

        self.assert_found(self.measure(unread), ("harness", "unreadable"))
        loop.unlink()
        self.assertNotEqual(self.measure(unread)["state"], "unchanged")
        loop.symlink_to(self.release / "harness")
        self.assertNotEqual(self.measure(unread)["state"], "unchanged")

    def test_harness_whose_bytes_were_never_read_is_never_unchanged(self) -> None:
        target = self.release / "harness"
        (self.current / "harness").symlink_to(target)
        target.unlink()
        os.mkfifo(target)

        unread = self.create()

        self.assert_found(self.measure(unread), ("harness", "unreadable"))
        target.unlink()
        target.write_text("harness", encoding="utf-8")
        self.assertNotEqual(self.measure(unread)["state"], "unchanged")


class MeasureArgumentTests(RuntimeCase):
    def setUp(self) -> None:
        super().setUp()
        self.pin = self.create()
        self.probe.asked.clear()

    def assert_pin_refused(self, pin: Any, code: str | None = None) -> None:
        self.assert_refused(lambda: runtime.measure(pin, self.probe, self.loaded()), code)
        self.assertEqual(self.probe.asked, [], "an invalid pin was measured")

    def test_null_pin_is_unknown(self) -> None:
        result = self.measure(None)

        self.assertEqual(result, {
            "schema_version": 1, "kind": "runtime_measurement", "state": "unknown",
            "reason": "pin_missing", "pin_digest": None, "release": None, "components": [],
            "differences": []})
        self.assertEqual(self.probe.asked, [])

    def test_other_version_of_the_pin_is_named(self) -> None:
        self.assert_pin_refused({**self.pin, "schema_version": 2, "further": 1},
                                "unsupported-version")
        for version in (True, 1.0, "1", None):
            with self.subTest(version=version):
                self.assert_pin_refused({**self.pin, "schema_version": version})

    def test_missing_or_further_field_of_the_pin_is_refused(self) -> None:
        for path in places(self.pin):
            if path and isinstance(path[-1], str):
                with self.subTest(missing=path):
                    pin = copy.deepcopy(self.pin)
                    holder = pin
                    for name in path[:-1]:
                        holder = holder[name]
                    del holder[path[-1]]
                    self.assert_pin_refused(pin)
        for path in ((), ("components", 0), ("components", 0, "digest")):
            with self.subTest(further=path):
                holder = self.pin
                for name in path:
                    holder = holder[name]
                self.assert_pin_refused(replaced(self.pin, path, {**holder, "further": None}))

    def test_contradictory_pin_is_refused(self) -> None:
        index = {row["component_id"]: number for number, row in enumerate(self.pin["components"])}
        rows = self.pin["components"]
        digest = known(sha256(b"x"))
        for name, field, value in (
                ("helper", "resolved", unknown()), ("helper", "digest", unknown()),
                ("rules", "digest", unknown()), ("profile", "resolved", unknown()),
                ("tool", "resolved", unknown()), ("tool", "version", unknown()),
                ("harness", "version", unknown()), ("harness", "resolved", unknown()),
                ("helper", "version", known("1.0")), ("helper", "digest", known("A" * 64)),
                ("helper", "digest", known("a" * 63)), ("helper", "resolved", known("release/helper")),
                ("helper", "location", "helper"), ("helper", "kind", "library"),
                ("helper", "component_id", "tool"), ("helper", "component_id", " "),
                ("tool", "version", known("a\nb")), ("tool", "version", known("")),
                ("helper", "digest", {**digest, "reason": "both"}),
                ("helper", "digest", {"value": None, "reason": None})):
            with self.subTest(name, field=field, value=value):
                self.assert_pin_refused(replaced(self.pin, ("components", index[name], field), value))
        for name in KINDS:
            with self.subTest(without=name):
                self.assert_pin_refused({**self.pin, "components": [
                    row for row in rows if row["component_id"] != name]})
        for changes in ({"components": []}, {"components": rows + rows[:1]}, {"release": ""},
                        {"release": "\ud800"}, {"created_at": "yesterday"},
                        {"kind": "runtime_measurement"}):
            with self.subTest(fields=list(changes)):
                self.assert_pin_refused({**self.pin, **changes})

    def test_malformed_value_anywhere_in_the_pin_is_refused_without_reading_it(self) -> None:
        for case, value in malformed().items():
            for path in places(self.pin):
                with self.subTest(case, path=path):
                    self.assert_pin_refused(replaced(self.pin, path, value))

    def test_rows_are_sorted_also_for_a_pin_in_another_order(self) -> None:
        self.probe.answers = {name: unknown() for name in VERSIONS}
        reordered = {**self.pin, "components": self.pin["components"][::-1]}

        result = self.measure(reordered)

        self.assert_found(result, ("harness", "unmeasured"), ("tool", "unmeasured"))
        self.assertEqual(result["pin_digest"], canonical_digest(reordered))

    def test_loaded_paths_have_no_default(self) -> None:
        with self.assertRaises(TypeError):
            runtime.measure(self.pin, self.probe)
        self.assertIs(inspect.signature(runtime.measure).parameters["loaded"].default,
                      inspect.Parameter.empty)

    def test_malformed_loaded_paths_are_refused(self) -> None:
        path = str(self.release / "helper")
        wrong: dict[str, Any] = {
            "null": None, "list": [], "bare path": {"helper": path}, "null path": {"helper": None},
            "relative path": {"helper": known("release/helper")}, "empty path": {"helper": known("")},
            "both null": {"helper": {"value": None, "reason": None}},
            "other component": {**self.loaded(), "tool": known(path)},
            "unknown component": {**self.loaded(), "further": known(path)},
            "key of another type": {**self.loaded(), 1: known(path)}}
        for place in ((), ("helper",), ("helper", "value"), ("helper", "reason")):
            wrong.update({f"{case} {place}": replaced(self.loaded(), place, value)
                          for case, value in malformed().items()})
        for case, loaded in wrong.items():
            with self.subTest(case):
                self.assert_refused(lambda: runtime.measure(self.pin, self.probe, loaded))
                self.assertEqual(self.probe.asked, [])
        for loaded in (None, [], {1: known(path)}, {"helper": path}):
            with self.subTest("null pin", loaded=loaded):
                self.assert_refused(lambda: runtime.measure(None, self.probe, loaded))

    def test_probe_that_is_no_function_is_refused(self) -> None:
        for probe in (None, "tool 1.0", known("tool 1.0"), Unprintable()):
            with self.subTest(type(probe).__name__):
                self.assert_refused(lambda: runtime.measure(self.pin, probe, self.loaded()))
                self.assert_refused(lambda: runtime.measure(None, probe, self.loaded()))

    def test_reason_that_canonical_json_cannot_hold_is_refused(self) -> None:
        broken = unknown("\ud800")
        index = [row["component_id"] for row in self.pin["components"]].index("helper")
        self.assert_pin_refused(replaced(self.pin, ("components", index, "version"), broken))
        self.assert_refused(lambda: runtime.measure(self.pin, self.probe, {"helper": broken}))
        self.probe.answers["tool"] = broken
        self.assert_refused(lambda: runtime.measure(self.pin, self.probe, self.loaded()))

    def test_malformed_answer_of_the_probe_is_refused(self) -> None:
        wrong: dict[str, Any] = {
            "null": None, "bare text": VERSIONS["tool"], "nothing": known(""), "blank": known("  "),
            "lines": known("tool\n1.0"), "surrogate": known("\ud800"), "no reason": unknown(""),
            "both": {"value": VERSIONS["tool"], "reason": "both"},
            "neither": {"value": None, "reason": None},
            "further": {**known(VERSIONS["tool"]), "further": 1}}
        for place in ((), ("value",), ("reason",)):
            wrong.update({f"{case} {place}": replaced(known(VERSIONS["tool"]), place, value)
                          for case, value in malformed().items()})
        for case, answer in wrong.items():
            with self.subTest(case):
                self.probe.answers["tool"] = answer
                self.assert_refused(lambda: runtime.measure(self.pin, self.probe, self.loaded()))
                self.assert_refused(self.create)


class DefaultProbeTests(RuntimeCase):
    shared: Path

    @classmethod
    def setUpClass(cls) -> None:
        """Share one program file, because macOS examines each new one when it first starts."""
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.shared = Path(temporary.name).resolve() / "program"

    def ask(self, body: str, **changes: Any) -> Any:
        path = program(self.shared, body)
        return runtime.probe_version(self.component(path), **changes)

    def component(self, path: Path) -> Json:
        return {"component_id": "tool", "kind": "tool", "location": str(path),
                "resolved": known(str(path))}

    def assert_silent(self, answer: Any) -> None:
        self.assertEqual(answer.keys(), {"value", "reason"})
        self.assertIsNone(answer["value"])
        self.assertTrue(answer["reason"].strip())

    def test_program_is_asked_for_its_version(self) -> None:
        self.assertEqual(self.ask('[ "$*" = "--version" ] && echo "tool 1.0"'), known("tool 1.0"))

    def test_whole_answer_counts_as_one_line(self) -> None:
        self.assertEqual(self.ask("printf 'tool 1.0\\n  library 2.0\\n\\n'"),
                         known("tool 1.0 library 2.0"))

    def test_program_without_a_clear_answer_is_unknown(self) -> None:
        for case, body in {
                "no output": "exit 0", "blank output": "echo ' '", "failure": "echo 1.0; exit 3",
                "error output": "echo 1.0 >&2", "invalid text": "printf '\\377'",
                "control character": "printf 'a\\033b'", "killed": "echo 1.0; kill -9 $$"}.items():
            with self.subTest(case):
                self.assert_silent(self.ask(body))

    def test_program_gets_none_of_the_input_of_its_caller(self) -> None:
        reader, writer = os.pipe()
        os.write(writer, b"input 1.0\n")
        os.close(writer)
        saved = os.dup(0)
        os.dup2(reader, 0)
        try:
            answer = self.ask("cat")
        finally:
            os.dup2(saved, 0)
            os.close(saved)
            os.close(reader)

        self.assert_silent(answer)

    def test_program_that_does_not_end_is_unknown_after_the_limit(self) -> None:
        started = time.monotonic()

        answer = self.ask("echo 1.0; exec sleep 30", limit=0.1)

        self.assert_silent(answer)
        self.assertLess(time.monotonic() - started, 10)
        self.assertEqual(inspect.signature(runtime.probe_version).parameters["limit"].default, 10)

    def test_limit_that_is_no_usable_number_is_refused_before_the_start(self) -> None:
        started = self.root / "started"
        path = program(self.root / "program", f"echo x > '{started}'; echo 1.0")
        unresolved = {**self.component(path), "resolved": unknown("target_missing")}
        wrong: dict[str, Any] = {
            **malformed(), "null": None, "text": "1", "list": [1], "negative": -1,
            "small negative": -0.001, "not a number": float("nan"), "infinite": float("inf"),
            "long": 1e30, "very long": 10 ** 400, "above a day": 24 * 60 * 60 + 1}
        for case, limit in wrong.items():
            for component in (self.component(path), unresolved):
                with self.subTest(case, resolved=component is not unresolved):
                    try:
                        self.assert_refused(lambda: runtime.probe_version(component, limit=limit))
                    except OverflowError:
                        self.fail("OverflowError instead of a refusal")
                    self.assertFalse(started.exists(), "the program was started")
                started.unlink(missing_ok=True)

    def test_usable_limits_are_accepted(self) -> None:
        self.assertEqual(self.ask("echo 1.0", limit=24 * 60 * 60), known("1.0"))
        self.assertEqual(self.ask("echo 1.0", limit=59.5), known("1.0"))
        self.assert_silent(self.ask("exec sleep 30", limit=0))

    def test_answer_above_the_size_limit_is_unknown(self) -> None:
        size = 64 * 1024
        body = "head -c {} /dev/zero | tr '\\0' x"
        self.assertEqual(self.ask(body.format(size)), known("x" * size))
        self.assert_silent(self.ask(body.format(size + 1)))

    def test_program_with_too_much_output_is_stopped_and_not_awaited(self) -> None:
        started = time.monotonic()

        answer = self.ask("head -c 100000 /dev/zero | tr '\\0' x; exec sleep 30", limit=6)

        self.assert_silent(answer)
        self.assertLess(time.monotonic() - started, 5)

    def leave_child(self, ending: str) -> tuple[str, int]:
        """Return a program that leaves a child, and a pipe that ends together with this child.

        The child ignores every signal that it can ignore. It is started before the program goes on.
        """
        pipe = Path(tempfile.mkdtemp(dir=self.root)) / "child"
        os.mkfifo(pipe)
        reader = os.open(pipe, os.O_RDONLY | os.O_NONBLOCK)
        self.addCleanup(os.close, reader)
        return (f"trap '' TERM HUP INT\nexec 9>'{pipe}'\nsleep 30 >/dev/null 2>&1 &\n"
                f"echo $! >&9\nexec 9>&-\n{ending}"), reader

    def assert_child_ends(self, reader: int) -> None:
        self.assert_process_ends(reader, int(os.read(reader, 100)))

    def assert_process_ends(self, reader: int, child: int) -> None:
        ended = bool(select.select([reader], [], [], 5)[0])
        if not ended:
            os.kill(child, signal.SIGKILL)
        self.assertTrue(ended, "a child of the program stayed")
        self.assertEqual(os.read(reader, 100), b"")

    def test_no_child_of_the_program_stays_after_any_answer(self) -> None:
        for case, ending, limit, answer in (
                ("success", "echo 1.0", 10, "1.0"), ("failure", "echo 1.0; exit 3", 10, None),
                ("no output", "exit 0", 10, None),
                ("too much output", "head -c 100000 /dev/zero; exec sleep 30", 6, None)):
            with self.subTest(case):
                body, reader = self.leave_child(ending)
                self.assertEqual(self.ask(body, limit=limit)["value"], answer)
                self.assert_child_ends(reader)

    def test_no_child_of_the_program_stays_after_the_time_limit(self) -> None:
        for limit in (0.3, 1, 5):
            body, reader = self.leave_child("exec sleep 30")
            self.assert_silent(self.ask(body, limit=limit))
            if child := os.read(reader, 100):
                self.assert_process_ends(reader, int(child))
                return
        self.fail("the program never started its child")

    def test_no_child_of_the_program_stays_after_an_exception(self) -> None:
        class Interruption(BaseException):
            pass

        def interrupt(number: int, frame: Any) -> None:
            """Raise as soon as the probe waits, and look again while the program is started."""
            inner = []
            while frame is not None and frame.f_code.co_name != "probe_version":
                inner.append(frame.f_code.co_name)
                frame = frame.f_back
            if frame is not None and inner and "__init__" not in inner:
                raise Interruption
            signal.setitimer(signal.ITIMER_REAL, 0.01)

        previous = signal.signal(signal.SIGALRM, interrupt)
        self.addCleanup(signal.signal, signal.SIGALRM, previous)
        self.addCleanup(signal.setitimer, signal.ITIMER_REAL, 0)
        body, reader = self.leave_child("kill -ALRM $PPID; exec sleep 30")

        started = time.monotonic()
        with self.assertRaises(Interruption):
            self.ask(body)

        self.assertLess(time.monotonic() - started, 20, "the program was awaited")
        self.assert_child_ends(reader)

    def test_group_is_signalled_only_while_the_program_holds_its_number(self) -> None:
        signal_group, held = os.killpg, []

        def observe(group: int, number: int) -> None:
            try:
                os.kill(group, 0)
                held.append(True)
            except ProcessLookupError:
                held.append(False)
            signal_group(group, number)

        for body, limit in (("echo 1.0", 10), ("exit 3", 10), ("exec sleep 30", 0.1),
                            ("exec >&-; exec sleep 30", 0.2)):
            with self.subTest(body), mock.patch.object(os, "killpg", observe):
                started = time.monotonic()
                answer = self.ask(body, limit=limit)
                self.assertLess(time.monotonic() - started, 20, "the program was awaited")
                self.assertEqual(answer["value"], "1.0" if body == "echo 1.0" else None)
                self.assertEqual(held, [True])
                held.clear()

    def test_nothing_is_signalled_when_the_caller_ignores_ended_children(self) -> None:
        previous = signal.signal(signal.SIGCHLD, signal.SIG_IGN)
        self.addCleanup(signal.signal, signal.SIGCHLD, previous)

        with mock.patch.object(os, "killpg") as signal_group:
            for body in ("echo 1.0", "echo 1.0; exit 3"):
                self.assert_silent(self.ask(body))

        signal_group.assert_not_called()
        started = time.monotonic()
        self.assert_silent(self.ask("exec sleep 30", limit=0.2))
        self.assertLess(time.monotonic() - started, 20, "the program was awaited")

    def test_no_program_starts_while_the_caller_handles_ended_children(self) -> None:
        def collect(number: int, frame: object) -> None:
            with contextlib.suppress(ChildProcessError):
                while os.waitpid(-1, os.WNOHANG)[0]:
                    pass

        started = self.root / "started"
        body = f"echo x > '{started}'; echo 1.0"
        self.addCleanup(signal.signal, signal.SIGCHLD, signal.getsignal(signal.SIGCHLD))
        for case, handler in (("collecting", collect), ("idle", lambda number, frame: None),
                              ("ignoring", signal.SIG_IGN)):
            with self.subTest(case):
                signal.signal(signal.SIGCHLD, handler)
                answer = self.ask(body)
                signal.signal(signal.SIGCHLD, signal.SIG_DFL)
                self.assert_silent(answer)
                self.assertIn("children", answer["reason"])
                self.assertFalse(started.exists(), "the program was started")
        with self.subTest("handler of another library"), mock.patch.object(
                signal, "getsignal", return_value=None):
            self.assert_silent(self.ask(body))
            self.assertFalse(started.exists(), "the program was started")
        self.assertEqual(self.ask(body), known("1.0"))

    def test_exit_code_that_is_lost_at_the_last_moment_is_no_success(self) -> None:
        def collect_first(group: int, number: int) -> None:
            os.waitpid(group, 0)
            raise ProcessLookupError

        for body in ("echo 1.0; exit 3", "echo 1.0"):
            with self.subTest(body), mock.patch.object(os, "killpg", collect_first):
                self.assert_silent(self.ask(body))

        def signal_and_collect(group: int, number: int) -> None:
            os.waitpid(group, 0)

        with mock.patch.object(os, "killpg", signal_and_collect):
            self.assert_silent(self.ask("echo 1.0; exit 3"))

    def test_program_that_another_thread_collects_is_unknown_and_not_signalled(self) -> None:
        pipe = self.root / "collected"
        os.mkfifo(pipe)

        def collect() -> None:
            """Take the program away, and let its output end only after that."""
            while True:
                try:
                    os.waitpid(-1, 0)
                    break
                except ChildProcessError:
                    time.sleep(0.001)
            pipe.write_text("done\n", encoding="utf-8")

        for body in ("exit 3", "exit 0"):
            with self.subTest(body), mock.patch.object(os, "killpg") as signal_group:
                collector = threading.Thread(target=collect)
                collector.start()
                answer = self.ask(f"echo 1.0\n(read line < '{pipe}') &\n{body}")
                collector.join()
                self.assert_silent(answer)
                signal_group.assert_not_called()

    def test_program_that_closes_its_output_first_is_awaited(self) -> None:
        self.assertEqual(self.ask("echo 1.0; exec >&-; sleep 0.2"), known("1.0"))
        self.assert_silent(self.ask("echo 1.0; exec >&-; sleep 0.05; exit 3"))

    def test_every_program_is_reaped(self) -> None:
        for body, limit in (("echo 1.0", 10), ("exit 3", 10), ("exec sleep 30", 0.1)):
            with self.subTest(body):
                self.ask(body, limit=limit)
                with self.assertRaises(ChildProcessError):
                    os.waitpid(-1, os.WNOHANG)

    def test_no_pipe_stays_open_after_a_probe(self) -> None:
        for body, limit in (("echo 1.0", 10), ("exit 3", 10), ("exec sleep 30", 0.1)):
            with self.subTest(body), warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                self.ask(body, limit=limit)
                gc.collect()
                self.assertEqual([str(warning.message) for warning in caught], [])

    def ask_with_late_end(self, body: str, seconds: float, *, limit: float = 10) -> Any:
        """Ask while the signal is refused and the system hands the ended program over late."""
        wait, signal_group, first = os.waitpid, os.killpg, []

        def refuse(group: int, number: int) -> None:
            with contextlib.suppress(PermissionError):
                signal_group(group, signal.SIGKILL)
            raise PermissionError

        def wait_late(child: int, options: int) -> tuple[int, int]:
            first.append(time.monotonic())
            if len(first) == 1 or time.monotonic() < first[0] + seconds:
                return 0, 0
            return wait(child, 0)

        def reap() -> None:
            with contextlib.suppress(ChildProcessError):
                while True:
                    wait(-1, 0)

        self.addCleanup(reap)
        with mock.patch.object(os, "killpg", refuse), mock.patch.object(
                os, "waitpid", wait_late), warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            answer = self.ask(body, limit=limit)
            gc.collect()
        self.assertEqual([str(warning.message) for warning in caught], [])
        with self.assertRaises(ChildProcessError, msg="the program was not reaped"):
            wait(-1, os.WNOHANG)
        return answer

    def test_ended_program_that_is_handed_over_late_keeps_its_answer(self) -> None:
        for seconds in (0, 0.3):
            with self.subTest(seconds=seconds):
                self.assertEqual(self.ask_with_late_end("echo 1.0", seconds), known("1.0"))

    def test_failed_program_that_is_handed_over_late_is_unknown(self) -> None:
        self.assertEqual(self.ask_with_late_end("echo 1.0; exit 3", 0), unknown("program failed"))

    def test_program_that_ends_while_its_signal_is_refused_is_reaped(self) -> None:
        self.assert_silent(self.ask_with_late_end("exec sleep 30", 0, limit=0.1))

    def test_lost_program_is_not_looked_for_later(self) -> None:
        def collect_first(group: int, number: int) -> None:
            os.waitpid(group, 0)
            raise ProcessLookupError

        def signal_and_collect(group: int, number: int) -> None:
            os.waitpid(group, 0)

        for collect in (collect_first, signal_and_collect):
            with self.subTest(collect.__name__), mock.patch.object(
                    os, "killpg", collect), warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                self.assert_silent(self.ask("echo 1.0"))
                gc.collect()
                self.assertEqual([str(warning.message) for warning in caught], [])

    def test_program_that_may_not_be_stopped_is_not_awaited(self) -> None:
        signal_group, refused = os.killpg, []

        def refuse(group: int, number: int) -> None:
            refused.append(group)
            raise PermissionError

        def end_program() -> None:
            for group in refused:
                with contextlib.suppress(ProcessLookupError, PermissionError):
                    signal_group(group, signal.SIGKILL)
                with contextlib.suppress(ChildProcessError):
                    os.waitpid(group, 0)

        self.addCleanup(end_program)
        started = time.monotonic()
        with mock.patch.object(os, "killpg", refuse), warnings.catch_warnings():
            warnings.simplefilter("ignore", ResourceWarning)
            self.assert_silent(self.ask("exec sleep 8", limit=0.1))

        self.assertLess(time.monotonic() - started, 5, "the program was awaited")
        self.assertEqual(len(refused), 1)

    def test_program_that_cannot_run_is_unknown(self) -> None:
        plain = self.root / "plain"
        plain.write_text("no program", encoding="utf-8")
        for path in (self.root / "absent", self.root, plain):
            with self.subTest(path.name):
                self.assert_silent(runtime.probe_version(self.component(path)))
        self.assert_silent(runtime.probe_version(
            {**self.component(plain), "resolved": unknown("target_missing")}))

    def test_malformed_component_is_refused(self) -> None:
        for case, value in malformed().items():
            for place in ((), ("resolved",), ("resolved", "value")):
                with self.subTest(case, place=place):
                    component = replaced(self.component(self.root / "absent"), place, value)
                    self.assert_refused(lambda: runtime.probe_version(component))
        self.assert_refused(lambda: runtime.probe_version(None))
        self.assert_refused(lambda: runtime.probe_version({}))
        self.assert_refused(lambda: runtime.probe_version(self.component(Path("relative"))))

    def test_failing_programs_are_never_unchanged_for_a_collecting_caller(self) -> None:
        broken = self.root / "broken"
        for name in VERSIONS:
            program(self.release / name, f"sleep 30 >/dev/null 2>&1 &\necho {name}\n"
                                         f"[ ! -e '{broken}' ]")
        pin = runtime.create_pin(self.components(), release=RELEASE, now=NOW,
                                 probe=runtime.probe_version)
        broken.touch()

        def collect(number: int, frame: object) -> None:
            with contextlib.suppress(ChildProcessError):
                while os.waitpid(-1, os.WNOHANG)[0]:
                    pass

        self.addCleanup(signal.signal, signal.SIGCHLD, signal.signal(signal.SIGCHLD, collect))
        for _ in range(3):
            result = runtime.measure(pin, runtime.probe_version, self.loaded())
            self.assert_found(result, ("harness", "unmeasured"), ("tool", "unmeasured"))

    def test_measurement_with_real_programs(self) -> None:
        library = self.release / "library"
        library.write_text("1.0", encoding="utf-8")
        for name in VERSIONS:
            program(self.release / name, f"echo {name} $(cat '{library}')")
        pin = runtime.create_pin(self.components(), release=RELEASE, now=NOW,
                                 probe=runtime.probe_version)

        def found() -> Facts:
            result = runtime.measure(pin, runtime.probe_version, self.loaded())
            self.assert_accepted_by_the_decision(result)
            return [(row["component_id"], row["reason"]) for row in result["differences"]]

        self.assertEqual(found(), [])
        library.write_text("1.1", encoding="utf-8")
        self.assertEqual(found(), [("harness", "version_changed"), ("tool", "version_changed")])
        library.write_text("1.0", encoding="utf-8")
        program(self.release / "tool", "exit 0")
        self.assertEqual(found(), [("tool", "bytes_changed"), ("tool", "unmeasured")])


if __name__ == "__main__":
    unittest.main()
