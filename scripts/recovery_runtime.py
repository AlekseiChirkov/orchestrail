"""Pin the runtime of an operation and compare the runtime that is really used with the pin.

`create_pin` records the target, the bytes and the version of every component once. `measure` takes
the same facts again and reports `unchanged`, `changed` or `unknown` with every difference. Both
only read: they write to no file and to no argument. A file is read into memory as a whole, and one
above MAXIMUM_FILE_BYTES counts as unreadable. An invalid argument raises ValueError.

What the result does not prove:

- A digest shows equal bytes and never who wrote them. Whoever can write the pin can also forge it.
- A directory is hashed over its listing. A file with exactly the bytes of that listing has the
  same digest, because the pin does not name the type of a target.
- The measurement describes one moment. A change while it runs is found where a second look can
  show it, and a later change is not.
- `loaded` is a statement of the caller. It names the resolved path that the process loaded, for
  another process the one that it reported, and is compared as text with the pinned target.

An exception of an injected probe is passed on to the caller.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
import hashlib
import json
import math
import os
import signal
import stat
import subprocess
from typing import Any

from codegraph_scope import ScopeError, read_entry, stamp
from recovery_decision import (DIFFERENCE_REASONS, _choice, _digest, _fields, _list, _observation,
                               _require, _text, _time, _unique, _version)

Json = dict[str, Any]
Probe = Callable[[Json], Any]

SCHEMA_VERSION = 1
KINDS = ("helper", "rules", "profile", "tool", "harness")
PROBED_KINDS = ("tool", "harness")
UNKNOWN_REASONS = ("unreadable", "unmeasured")
MAXIMUM_FILE_BYTES = 1024 ** 3
PROBE_SECONDS = 10

_REQUESTED_FIELDS = ("component_id", "kind", "location")
_MEASURED_FIELDS = ("resolved", "digest", "version")
_PIN_FIELDS = ("schema_version", "kind", "release", "created_at", "components")


class _Unreadable(Exception):
    """A target whose bytes cannot be established."""


def _known(value: str) -> Json:
    return {"value": value, "reason": None}


def _unknown(reason: str) -> Json:
    return {"value": None, "reason": reason}


# Arguments

def _line(value: Any) -> None:
    """Accept a line of text that canonical JSON can hold."""
    _text(value)
    value.encode()


def _path(value: Any) -> None:
    _line(value)
    _require(os.path.isabs(value), "expected an absolute path")


def _fact(value: Any, validate: Callable[[Any], object]) -> None:
    _observation(value, validate)
    if value["reason"] is not None:
        _line(value["reason"])


def _named(row: Json) -> None:
    _line(row["component_id"])
    _choice(row["kind"], KINDS)
    _path(row["location"])


def _requested(row: Any) -> None:
    _fields(row, _REQUESTED_FIELDS)
    _named(row)


def _pinned(row: Any) -> None:
    _fields(row, _REQUESTED_FIELDS + _MEASURED_FIELDS)
    _named(row)
    for name, validate in (("resolved", _path), ("digest", _digest), ("version", _line)):
        _fact(row[name], validate)
    target, content, version = (row[name]["value"] is not None for name in _MEASURED_FIELDS)
    _require(target or not content, "a digest needs its target")
    _require(content or row["kind"] == "harness", "a component needs its target and digest")
    _require(version == (row["kind"] in PROBED_KINDS),
             "a tool and a harness have a version, and no other component has one")


def _components(rows: Any, validate: Callable[[Any], None]) -> None:
    _list(rows, validate)
    _unique(row["component_id"] for row in rows)
    _require({row["kind"] for row in rows} == set(KINDS), f"expected every kind of {KINDS}")


def _validate_pin(pin: Any) -> None:
    _version(pin, "runtime_pin")
    _fields(pin, _PIN_FIELDS)
    _line(pin["release"])
    _time(pin["created_at"])
    _components(pin["components"], _pinned)


def _validate_loaded(loaded: Any) -> None:
    _require(isinstance(loaded, dict), "expected an object of loaded paths")
    for name, path in loaded.items():
        _line(name)
        _fact(path, _path)


# Files

def _canonical_digest(value: Any) -> str:
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()


def _resolve(location: str) -> Json:
    """Return the real path, and tell a target that is proven absent from an unreadable one."""
    try:
        target = os.path.realpath(location, strict=True)
        target.encode()
    except (FileNotFoundError, NotADirectoryError):
        return _unknown("target_missing")
    except (OSError, UnicodeError):
        return _unknown("unreadable")
    return _known(target)


def _file_digest(path: str, info: os.stat_result) -> str:
    """Hash one regular file that is the same before and after it is read."""
    data = read_entry(None, path, stamp(info), MAXIMUM_FILE_BYTES, math.inf, "unreadable")
    return hashlib.sha256(data).hexdigest()


def _entry_type(root: str, path: str, mode: int) -> str:
    if stat.S_ISDIR(mode):
        return "directory"
    if stat.S_ISREG(mode):
        return "file"
    inside = stat.S_ISLNK(mode) and os.path.commonpath(
        [root, os.path.realpath(path, strict=True)]) == root
    if not inside:
        raise _Unreadable
    return "link"


def _entries(root: str) -> Iterator[tuple[str, str, os.stat_result]]:
    """Yield path, type and status of everything below a directory without following a link."""
    waiting = [root]
    while waiting:
        directory = waiting.pop()
        for name in os.listdir(directory):
            path = os.path.join(directory, name)
            info = os.lstat(path)
            kind = _entry_type(root, path, info.st_mode)
            if kind == "directory":
                waiting.append(path)
            yield path, kind, info


def _directory_digest(root: str) -> str:
    entries = sorted(_entries(root), key=lambda entry: entry[0])
    rows = []
    for path, kind, info in entries:
        content = {"directory": lambda: None, "link": lambda: os.readlink(path),
                   "file": lambda: _file_digest(path, info)}[kind]()
        rows.append([os.path.relpath(path, root), kind, content])
    again = sorted(_entries(root), key=lambda entry: entry[0])
    if [(path, stamp(info)) for path, _, info in entries] != [
            (path, stamp(info)) for path, _, info in again]:
        raise _Unreadable
    return _canonical_digest({"kind": "directory", "entries": rows})


def _target_digest(target: str) -> Json:
    try:
        info = os.lstat(target)
        if stat.S_ISDIR(info.st_mode):
            return _known(_directory_digest(target))
        if stat.S_ISREG(info.st_mode):
            return _known(_file_digest(target, info))
    except (OSError, UnicodeError, ScopeError, _Unreadable):
        pass
    return _unknown("unreadable")


def _content(location: str) -> tuple[Json, Json]:
    """Return target and digest of a location that names the same target after the reading."""
    resolved = _resolve(location)
    if resolved["value"] is None:
        return resolved, dict(resolved)
    digest = _target_digest(resolved["value"])
    after = _resolve(location)
    return (resolved, digest) if after == resolved else (after, _unknown("unreadable"))


# Versions

def _stop(process: subprocess.Popen[bytes]) -> None:
    """End the program together with everything that it started."""
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        process.kill()


def probe_version(component: Any, *, limit: float = PROBE_SECONDS) -> Json:
    """Return what the resolved program prints for `--version`, as one line of text."""
    _require(isinstance(component, dict) and "resolved" in component,
             "expected a component with its resolved target")
    _fact(component["resolved"], _path)
    if component["resolved"]["value"] is None:
        return _unknown("no program")
    try:
        process = subprocess.Popen(
            [component["resolved"]["value"], "--version"], stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        return _unknown("program not started")
    with process:
        try:
            output, _ = process.communicate(timeout=limit)
        except subprocess.TimeoutExpired:
            _stop(process)
            return _unknown("time limit")
        except BaseException:
            _stop(process)
            raise
    if process.returncode != 0:
        return _unknown("program failed")
    try:
        text = " ".join(output.decode().split())
        _line(text)
    except ValueError:
        return _unknown("no clear answer")
    return _known(text)


def _ask(row: Json, probe: Probe) -> tuple[Json, Json]:
    """Return the target that was asked and its version."""
    target = _resolve(row["location"])
    answer = probe({**{name: row[name] for name in _REQUESTED_FIELDS}, "resolved": dict(target)})
    _fact(answer, _line)
    return target, dict(answer)


def _observe(rows: list[Json], probe: Probe) -> list[Json]:
    """Measure every component, the files after all probes so that a change by a probe is found."""
    asked = {row["component_id"]: _ask(row, probe) for row in rows if row["kind"] in PROBED_KINDS}
    found = []
    for row in rows:
        resolved, digest = _content(row["location"])
        target, version = asked.get(row["component_id"], (resolved, _unknown("not_applicable")))
        if target != resolved:
            version = _unknown("program exchanged after the probe")
        found.append({"resolved": resolved, "digest": digest, "version": version})
    return found


# Pin and comparison

def create_pin(components: Any, *, release: Any, now: Any, probe: Any) -> Json:
    """Return the pin of the present runtime, or refuse when a required fact is missing."""
    _require(callable(probe), "expected a probe function")
    _components(components, _requested)
    _line(release)
    _time(now)
    rows = sorted(components, key=lambda row: row["component_id"])
    pin = {"schema_version": SCHEMA_VERSION, "kind": "runtime_pin", "release": release,
           "created_at": now,
           "components": [{**row, **found} for row, found in zip(rows, _observe(rows, probe))]}
    _validate_pin(pin)
    return pin


def _content_differences(row: Json, found: Json) -> Iterator[tuple[str, Any, Any]]:
    target, digest = row["resolved"]["value"], row["digest"]["value"]
    present, content = found["resolved"]["value"], found["digest"]["value"]
    if present is None:
        if found["resolved"]["reason"] == "unreadable":
            yield "unreadable", digest, None
        elif target is not None:
            yield "target_missing", target, None
        elif row["resolved"]["reason"] != "target_missing":
            yield "unreadable", None, None
        return
    if present != target:
        yield "target_moved", target, present
    if content is None or (digest is None and target is not None):
        yield "unreadable", digest, content
    elif digest is not None and content != digest:
        yield "bytes_changed", digest, content


def _text_difference(reason: str, pinned: str, effective: str | None) -> Iterator[
        tuple[str, Any, Any]]:
    if effective is None:
        yield "unmeasured", pinned, None
    elif effective != pinned:
        yield reason, pinned, effective


def _differences(row: Json, found: Json, loaded: Json) -> list[Json]:
    differences = list(_content_differences(row, found))
    if row["kind"] == "helper":
        path = loaded.get(row["component_id"], _unknown("not reported"))
        differences += _text_difference("loaded_elsewhere", row["resolved"]["value"], path["value"])
    if row["kind"] in PROBED_KINDS:
        differences += _text_difference("version_changed", row["version"]["value"],
                                        found["version"]["value"])
    differences.sort(key=lambda difference: DIFFERENCE_REASONS.index(difference[0]))
    return [{"component_id": row["component_id"], "reason": reason, "pinned": pinned,
             "effective": effective} for reason, pinned, effective in differences]


def _state(differences: list[Json]) -> str:
    if any(difference["reason"] not in UNKNOWN_REASONS for difference in differences):
        return "changed"
    return "unknown" if differences else "unchanged"


def measure(pin: Any, probe: Any, loaded: Any) -> Json:
    """Compare the present runtime with its pin and report every difference."""
    _require(callable(probe), "expected a probe function")
    _validate_loaded(loaded)
    result: Json = {"schema_version": SCHEMA_VERSION, "kind": "runtime_measurement"}
    if pin is None:
        return {**result, "state": "unknown", "reason": "pin_missing", "pin_digest": None,
                "release": None, "components": [], "differences": []}
    _validate_pin(pin)
    _require(loaded.keys() <= {row["component_id"] for row in pin["components"]
                               if row["kind"] == "helper"}, "loaded names no pinned helper")
    rows = sorted(pin["components"], key=lambda row: row["component_id"])
    components: list[Json] = []
    differences: list[Json] = []
    for row, found in zip(rows, _observe(rows, probe)):
        own = _differences(row, found, loaded)
        components.append({"component_id": row["component_id"], "state": _state(own), **found})
        differences += own
    return {**result, "state": _state(differences), "reason": None,
            "pin_digest": _canonical_digest(pin), "release": pin["release"],
            "components": components, "differences": differences}
