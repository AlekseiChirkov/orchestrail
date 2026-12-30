#!/usr/bin/env python3
"""Pass the output of a finish on and leave a pointer to it for the observer.

`relay` copies standard input to standard output and only then saves the exact bytes and one hint,
if they are a complete finish response. `managed` leaves one hint for a delivery whose record keeps
the receipt. A hint is a pointer and never a proof.

A private file can stay in the registry directory, where no pass looks for hints, if a save is
interrupted. Output above 16 MiB is passed on and not saved.

Nothing is saved unless the variable ORCHESTRAIL_OBSERVER_POLICY names a private policy in which the
owner enabled the observer and its hints, confirmed the retention with a reference and listed the
checkout. The registry must be outside every Git repository. A pass checks more. The save runs in a
process of its own, takes no lock and is ended after one second. Whatever happens to it, the output
is complete, no message is printed and the exit code is 0.
"""
from __future__ import annotations

from collections.abc import Callable
import hashlib
import json
import os
from pathlib import Path
import secrets
import select
import signal
import stat
import sys
from time import monotonic, sleep
from typing import Any
import unicodedata

VARIABLE = "ORCHESTRAIL_OBSERVER_POLICY"
DEADLINE_SECONDS = 1.0
RESPONSE_LIMIT = 16 * 1024 * 1024  # The observer reads no larger file.
CHUNK = 1024 * 1024
POLL_SECONDS = 0.005
_ENDING_SIGNALS = (signal.SIGHUP, signal.SIGINT, signal.SIGQUIT, signal.SIGTERM)
_POLICY_FIELDS = {"schema_version", "kind", "policy_id", "revision", "enabled", "project_id",
                  "registry", "checkouts", "tasks", "closures", "roster", "hints", "retention",
                  "interval_seconds", "lease_seconds", "deadline_seconds"}

Json = dict[str, Any]


# Output

def _read_some() -> bytes:
    while True:
        try:
            return os.read(0, CHUNK)
        except BlockingIOError:
            select.select([0], [], [])


def _write_all(data: bytes) -> None:
    remaining = memoryview(data)
    while remaining:
        try:
            remaining = remaining[os.write(1, remaining):]
        except BlockingIOError:
            select.select([], [1], [])


def _copy() -> bytes | None:
    """Copy the whole input to the output. Return it if it was delivered and is not too large.

    The input is read to its end in every case, so that the finish never sees a closed pipe.
    """
    kept: bytearray | None = bytearray()
    is_open = True
    try:
        while data := _read_some():
            if is_open:
                try:
                    _write_all(data)
                except OSError:
                    is_open, kept = False, None
            if kept is not None:
                kept += data
                if len(kept) > RESPONSE_LIMIT:
                    kept = None
    except OSError:
        return None
    return None if kept is None else bytes(kept)


# Checks

def _require(condition: bool) -> None:
    if not condition:
        raise ValueError("nothing to save")


def _object(pairs: list[tuple[str, Any]]) -> Json:
    document = dict(pairs)
    _require(len(document) == len(pairs))
    return document


def _parse(data: bytes) -> Json:
    document = json.loads(data, object_pairs_hook=_object)
    _require(isinstance(document, dict) and type(document.get("schema_version")) is int
             and document["schema_version"] == 1)
    return document


def _require_path(value: Any) -> None:
    """Accept only an absolute path in its shortest spelling."""
    _require(isinstance(value, str) and value.startswith("/") and not value.startswith("//")
             and value != "/" and os.path.normpath(value) == value
             and not any(unicodedata.category(char) in ("Cc", "Cs") for char in value))


def _relative(path: Any, root: Path) -> str:
    _require_path(path)
    return Path(path).relative_to(root).as_posix()


def _require_private(descriptor: int, is_type: Callable[[int], bool]) -> None:
    info = os.fstat(descriptor)
    _require(is_type(info.st_mode) and not info.st_mode & 0o077 and info.st_uid == os.getuid())


def _open_directory(path: str, parent: int | None = None) -> int:
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
    _require_private(descriptor, stat.S_ISDIR)
    return descriptor


def _read_private(path: str, parent: int | None = None) -> bytes:
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
    with os.fdopen(descriptor, "rb") as stream:
        _require_private(descriptor, stat.S_ISREG)
        data = stream.read(RESPONSE_LIMIT + 1)
    _require(len(data) <= RESPONSE_LIMIT)
    return data


def _permitted_registry(checkout: str) -> str:
    """Return the registry of the policy, if the owner permits hints for this checkout."""
    path = os.environ[VARIABLE]
    _require_path(path)
    policy = _parse(_read_private(path))
    _require(policy.keys() == _POLICY_FIELDS and policy["kind"] == "observer_policy")
    _require(policy["enabled"] is True and policy["hints"] is True)
    retention = policy["retention"]
    _require(isinstance(retention, dict) and retention.get("confirmed") is True
             and isinstance(retention.get("reference"), str) and bool(retention["reference"].strip()))
    _require(isinstance(policy["checkouts"], list) and checkout in policy["checkouts"])
    _require_path(policy["registry"])
    registry = Path(policy["registry"])
    for place in (registry, *registry.parents, *registry.resolve().parents):
        _require(not os.path.lexists(place / ".git") and not all(
            os.path.lexists(place / name) for name in ("HEAD", "objects", "refs")))
    return policy["registry"]


# Save

def _install(registry: int, folder: str, data: bytes) -> str:
    """Save bytes under their digest without a replacement, and return the digest."""
    digest = hashlib.sha256(data).hexdigest()
    try:
        os.mkdir(folder, 0o700, dir_fd=registry)
    except FileExistsError:
        pass
    directory = _open_directory(folder, registry)
    # A link to a complete file replaces nothing and follows no link at its new place.
    staged = f".report-{secrets.token_hex(16)}.tmp"
    descriptor = os.open(staged, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600,
                         dir_fd=registry)
    try:
        remaining = memoryview(data)
        while remaining:
            remaining = remaining[os.write(descriptor, remaining):]
        os.fsync(descriptor)
        os.link(staged, f"{digest}.json", src_dir_fd=registry, dst_dir_fd=directory,
                follow_symlinks=False)
    except FileExistsError:
        _require(_read_private(f"{digest}.json", directory) == data)
    finally:
        os.unlink(staged, dir_fd=registry)
    os.fsync(directory)
    os.fsync(registry)
    return digest


def _save_hint(registry: int, mode: str, checkout: str, spec: str, task: str | None,
               response_digest: str | None) -> None:
    _install(registry, "hints", json.dumps({
        "schema_version": 1, "kind": "finalization_hint", "mode": mode, "checkout": checkout,
        "spec_path": spec, "task_path": task, "response_digest": response_digest},
        sort_keys=True).encode())


def _save_response(data: bytes) -> None:
    answer = _parse(data)
    _require((answer["command"], answer["status"]) == ("finish", "complete")
             and answer["complete"] is True)
    _require_path(answer["journal_path"])
    root = Path(answer["journal_path"]).parents[4]
    resolution = answer["resolution"]
    spec, task = (_relative(resolution[name], root) for name in ("spec_path", "original_task_path"))
    registry = _open_directory(_permitted_registry(str(root)))
    _save_hint(registry, "standalone", str(root), spec, task, _install(registry, "responses", data))


def _save_managed(checkout: str, spec: str) -> None:
    _require_path(checkout)
    _require_path(f"/{spec}")
    _save_hint(_open_directory(_permitted_registry(checkout)), "managed", checkout, spec, None, None)


def _detach() -> None:
    """Leave the output to the caller, and end this process also if nobody else does."""
    os.umask(0o077)  # The mask of the caller could take the rights of the owner away.
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    signal.setitimer(signal.ITIMER_REAL, DEADLINE_SECONDS)
    for descriptor in range(3):
        try:
            os.close(descriptor)
        except OSError:
            pass
    empty = os.open(os.devnull, os.O_RDWR)
    for descriptor in range(3):
        if descriptor != empty:
            os.dup2(empty, descriptor)


def _run_apart(save: Callable[[], None]) -> None:
    """Run a save in its own process for at most the deadline. Its outcome is not reported."""
    deadline = monotonic() + DEADLINE_SECONDS
    child = os.fork()
    if child == 0:
        try:
            _detach()
            save()
        finally:
            os._exit(0)
    while monotonic() < deadline:
        if os.waitpid(child, os.WNOHANG)[0]:
            return
        sleep(POLL_SECONDS)
    os.kill(child, signal.SIGKILL)


def main(arguments: list[str]) -> None:
    for number in _ENDING_SIGNALS:
        signal.signal(number, signal.SIG_IGN)
    save: Callable[[], None] | None = None
    if arguments[:1] == ["managed"]:
        if len(arguments) == 5 and (arguments[1], arguments[3]) == ("--checkout", "--spec"):
            save = lambda: _save_managed(arguments[2], arguments[4])
    else:  # A wrong argument must not cost the output.
        data = _copy()
        if data and arguments == ["relay"]:
            save = lambda: _save_response(data)
    if save is not None and os.environ.get(VARIABLE):
        _run_apart(save)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    finally:
        os._exit(0)
