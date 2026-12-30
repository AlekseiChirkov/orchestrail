"""Pin the runtime of an operation and compare the runtime that is really used with the pin.

`create_pin` records the target, the bytes and the version of every component once. `measure` takes
the same facts again and reports `unchanged`, `changed` or `unknown` with every difference. Both
only read: they write to no file and to no argument. A file is read into memory as a whole, and one
above MAXIMUM_FILE_BYTES counts as unreadable. An invalid argument raises ValueError.

What the result does not prove:

- A digest shows equal bytes and never who wrote them. Whoever can write the pin can also forge it.
- A directory is hashed over its listing. A file with exactly the bytes of that listing has the
  same digest, because the pin does not name the type of a target.
- Each component is measured at its own moment. A change while it is read is found where a second
  look can show it, and a later change is not. A program that is exchanged only while its probe runs
  and then restored is not seen.
- `loaded` is a statement of the caller. It names the resolved path that the process loaded, for
  another process the one that it reported, and is compared as text with the pinned target.

`probe_version` starts no program while the process handles SIGCHLD in another way than the default,
because the exit code could be lost. The version is then unknown. After a probe it stops the process
group of the program and reaps the program only then, so the number of the group stays taken. It
waits for that at most STOP_SECONDS and then gives an unknown version. Limits:

- A setting is seen only if it was made with `signal` or before Python started. Other code in the
  process can change it later without a sign. A lost exit code still makes the version unknown.
- A child that made its own group or session may stay. If the system refuses the signal, a program
  that had already ended keeps its version. One that still runs gets REFUSED_SECONDS to end, its
  version is unknown, and it may stay.
- A thread that collects every child can take the program away. A lost exit code makes the version
  unknown, and what the program left may stay. If this happens between the last check and the
  signal, the signal can reach a number that is free or used again.

An exception of an injected probe is passed on to the caller.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
import contextlib
import hashlib
import json
import math
import os
import select
import selectors
import signal
import stat
import subprocess
import time
from typing import IO, Any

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
STOP_SECONDS = 5
REFUSED_SECONDS = 0.1
MAXIMUM_PROBE_SECONDS = 24 * 60 * 60
MAXIMUM_PROBE_BYTES = 64 * 1024
_MAXIMUM_LINKS = 64

_REQUESTED_FIELDS = ("component_id", "kind", "location")
_MEASURED_FIELDS = ("resolved", "digest", "version")
_PIN_FIELDS = ("schema_version", "kind", "release", "created_at", "components")


class _Unreadable(Exception):
    """A target whose bytes cannot be established."""


class _Silent(Exception):
    """A program without a usable answer, with the reason."""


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
        os.stat(location)  # The system refuses a chain of links that realpath would follow.
        target = os.path.realpath(location, strict=True)
        target.encode()
    except (FileNotFoundError, NotADirectoryError):
        return _unknown("target_missing")
    except (OSError, UnicodeError, RecursionError):
        return _unknown("unreadable")
    return _known(target)


def _file_digest(path: str, info: os.stat_result) -> str:
    """Hash one regular file that is the same before and after it is read."""
    data = read_entry(None, path, stamp(info), MAXIMUM_FILE_BYTES, math.inf, "unreadable")
    return hashlib.sha256(data).hexdigest()


def _is_within(path: str, directory: str) -> bool:
    return os.path.commonpath([path, directory]) == directory


def _stays_within(root: str, link: str) -> bool:
    """Follow a link step by step and tell whether only the directory itself decides its target.

    A step may touch the directory, a place below it, or one of its own parents. Another place
    could change without a trace in the listing, for example a link that leads back inside.
    """
    os.stat(link)  # The system refuses a missing target, a loop and a path through a file.
    current, waiting, links = os.path.dirname(link), [os.path.basename(link)], 0
    while waiting:
        name = waiting.pop()
        if name in ("", "."):
            continue
        if name == "..":
            current = os.path.dirname(current)
            continue
        path = os.path.join(current, name)
        if not _is_within(path, root) and not _is_within(root, path):
            return False
        if not stat.S_ISLNK(os.lstat(path).st_mode):
            current = path
            continue
        links += 1
        if links > _MAXIMUM_LINKS:
            return False
        text = os.readlink(path)
        waiting.extend(reversed(text.split("/")))
        if os.path.isabs(text):
            current = "/"
    return _is_within(current, root)


def _entry_type(root: str, path: str, mode: int) -> str:
    if stat.S_ISDIR(mode):
        return "directory"
    if stat.S_ISREG(mode):
        return "file"
    if stat.S_ISLNK(mode) and _stays_within(root, path):
        return "link"
    raise _Unreadable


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

def _has_ended(process: subprocess.Popen[bytes]) -> bool:
    """Tell whether the program has ended, and leave it unreaped so that its number stays taken.

    ChildProcessError or ProcessLookupError means that something else has collected it.
    """
    if hasattr(os, "waitid"):
        return os.waitid(os.P_PID, process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None
    queue = select.kqueue()  # Older Python versions have no waitid on macOS.
    try:
        event = select.kevent(process.pid, select.KQ_FILTER_PROC, select.KQ_EV_ADD,
                              select.KQ_NOTE_EXIT)
        ended = bool(queue.control([event], 1, 0))
    finally:
        queue.close()
    if ended:  # The queue reports a program that was already collected in the same way.
        with contextlib.suppress(PermissionError):
            os.kill(process.pid, 0)
    return ended


def _finish(process: subprocess.Popen[bytes]) -> int | None:
    """Stop the process group, then reap the program and return its exit code if it is known.

    Popen would report 0 for a lost exit code and could wait without a limit, so it is not asked.
    """
    seconds, ended = STOP_SECONDS, False
    try:
        ended = _has_ended(process)
        os.killpg(process.pid, signal.SIGKILL)
    except (ChildProcessError, ProcessLookupError):
        process.returncode = 0  # Popen must not look for a number that is no longer its own.
        return None
    except PermissionError:  # Refused, or on macOS a group that has only ended processes.
        if not ended:
            seconds = REFUSED_SECONDS
    deadline = time.monotonic() + seconds
    while True:  # An ended program can be handed over a moment later than it is reported.
        try:
            found, status = os.waitpid(process.pid, os.WNOHANG)
        except ChildProcessError:
            process.returncode = 0
            return None
        if found:
            process.returncode = os.waitstatus_to_exitcode(status)
            return process.returncode
        if time.monotonic() >= deadline:
            return None
        time.sleep(0.001)


def _printed(process: subprocess.Popen[bytes], pipe: IO[bytes], limit: float) -> bytes:
    """Return what the program prints until it ends, within the limits of time and size."""
    deadline = time.monotonic() + limit
    output = bytearray()
    with selectors.DefaultSelector() as selector:
        selector.register(pipe, selectors.EVENT_READ)
        while True:
            seconds = deadline - time.monotonic()
            if seconds <= 0 or not selector.select(seconds):
                raise _Silent("time limit")
            block = os.read(pipe.fileno(), MAXIMUM_PROBE_BYTES + 1 - len(output))
            if not block:
                break
            output += block
            if len(output) > MAXIMUM_PROBE_BYTES:
                raise _Silent("too much output")
    pause = 0.001
    while not _has_ended(process):
        if time.monotonic() >= deadline:
            raise _Silent("time limit")
        time.sleep(pause)
        pause = min(2 * pause, 0.05)
    return bytes(output)


def _run(program: str, limit: float) -> str:
    """Return the answer of a program as one line, or raise _Silent."""
    if signal.getsignal(signal.SIGCHLD) is not signal.SIG_DFL:
        raise _Silent("the caller handles ended children itself")
    try:
        process = subprocess.Popen(
            [program, "--version"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        raise _Silent("program not started") from None
    assert process.stdout is not None
    with process.stdout as pipe:  # A pipe that is left open gives the caller a ResourceWarning.
        try:
            output = _printed(process, pipe, limit)
        except (ChildProcessError, ProcessLookupError):
            raise _Silent("exit code lost") from None
        finally:
            code = _finish(process)
    if code != 0:
        raise _Silent("exit code lost" if code is None else "program failed")
    try:
        text = " ".join(output.decode().split())
        _line(text)
    except ValueError:
        raise _Silent("no clear answer") from None
    return text


def probe_version(component: Any, *, limit: Any = PROBE_SECONDS) -> Json:
    """Return what the resolved program prints for `--version`, as one line of text.

    The limit is a number of seconds up to MAXIMUM_PROBE_SECONDS. An answer above
    MAXIMUM_PROBE_BYTES is no answer.
    """
    _require(isinstance(component, dict) and "resolved" in component,
             "expected a component with its resolved target")
    _fact(component["resolved"], _path)
    _require(type(limit) in (int, float) and 0 <= limit <= MAXIMUM_PROBE_SECONDS,
             f"expected a limit from 0 to {MAXIMUM_PROBE_SECONDS} seconds")
    if component["resolved"]["value"] is None:
        return _unknown("no program")
    try:
        return _known(_run(component["resolved"]["value"], limit))
    except _Silent as silent:
        return _unknown(str(silent))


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
